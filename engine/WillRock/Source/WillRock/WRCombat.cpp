#include "WRRange.h"
#include "WRWeaponFX.h"
#include "WRMinotaur.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
bool IsTarget(AActor* Actor)
{
    return IsValid(Actor) && (Actor->ActorHasTag(TEXT("Bull")) || Actor->IsA<AWRMinotaur>());
}

TArray<AActor*> NearbyTargets(AActor* Owner,const FVector& Center,double Radius)
{
    TArray<FOverlapResult> Overlaps;
    Owner->GetWorld()->OverlapMultiByObjectType(Overlaps,Center,FQuat::Identity,
        FCollisionObjectQueryParams::AllObjects,FCollisionShape::MakeSphere(Radius),
        FCollisionQueryParams(NAME_None,false,Owner));
    TArray<AActor*> Result;
    for (const auto& Hit:Overlaps)
    {
        auto* Actor=Hit.GetActor();
        if (IsTarget(Actor) && FVector::DistSquared(Center,Actor->GetActorLocation())<=Radius*Radius)
            Result.AddUnique(Actor);
    }
    return Result;
}

// Mesh-space tip markers sampled from the original release poses, in UE axes.
const FVector Tips[]={
    {},{}, {26.5,-1.76,5.93},{89.9,-1.14,8.58},{112.64,3.805,-2.714},
    {32.7,1.33,.48},{95.35,4.06,1.23},{11,-12.1,12.3},{37.84,-10.2,13.77},
    {-39.26,-20.97,18.96},{8.747,14.449,23.511},{47.91,11.77,6.22}
};
}

void AWRRangePlayer::Strike(WR::Weapon W,AActor* Target,const FVector& Point,int32 Power)
{
    if (!IsValid(Target)) return;
    if (auto* Monster=Cast<AWRMinotaur>(Target))
        Monster->WeaponHit(W,Power,FX,Recording(WR::Medusa,TEXT("opp_break")));
    else if (Target->ActorHasTag(TEXT("Bull")))
    {
        if (W==WR::Medusa) Cue(W,TEXT("opp_break"),&Point);
        Target->Destroy();
    }
    else if (Target->CanBeDamaged())
        UGameplayStatics::ApplyDamage(Target,Power,GetController(),this,nullptr);
}

void AWRRangePlayer::FireWeapon()
{
    const auto W=Kit.Active;
    const FVector Eye=Camera->GetComponentLocation();
    const FRotator Aim=Controller ? Controller->GetControlRotation() : Camera->GetComponentRotation();
    const FVector Forward=Aim.Vector();
    const FCollisionQueryParams Q(NAME_None,false,this);
    FVector Muzzle=Camera->GetComponentLocation()+Aim.RotateVector(Arms->GetRelativeTransform().TransformPosition(Tips[W]));
    FHitResult Hit;
    if (W==WR::Shovel)
    {
        if (GetWorld()->SweepSingleByChannel(Hit,Eye,Eye+Forward*185,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(12),Q))
        {
            Cue(W,IsTarget(Hit.GetActor()) ? TEXT("hit_body") : TEXT("hit_wall"),&Hit.ImpactPoint);
            FX->Impact(W,Hit.ImpactPoint,Hit.ImpactNormal);
            Strike(W,Hit.GetActor(),Hit.ImpactPoint,1);
        }
        return;
    }
    // Never spawn a projectile behind an intervening wall.
    if (GetWorld()->LineTraceSingleByChannel(Hit,Eye,Muzzle,ECC_Visibility,Q))
        Muzzle=Hit.ImpactPoint+Hit.ImpactNormal*6;
    if (W==WR::Mini)
    {
        if (!IsValid(Motor) || !Motor->IsPlaying()) Motor=UGameplayStatics::SpawnSound2D(this,Recording(W,TEXT("shoot")));
    }
    else if (W==WR::Shotgun) Cue(W,Kit.Loaded[W] ? TEXT("shoot_recharge") : TEXT("shoot_last"));
    else if (W==WR::Bow && !Kit.Loaded[W]) Cue(W,TEXT("shoot_last"));
    else Cue(W,W==WR::Medusa ? TEXT("gun_shoot") : TEXT("shoot"));
    FX->Muzzle(W,Muzzle,Aim);
    const FVector End=Eye+Forward*20000;
    if (W==WR::Colt || W==WR::Shotgun || W==WR::Lewis || W==WR::Mini)
    {
        TMap<AActor*,int32> Hits;
        const int32 Pellets=W==WR::Shotgun ? 8 : 1;
        for (int32 I=0; I<Pellets; ++I)
        {
            const float Angle=I*2*PI/7;
            const FVector Offset=I==0 ? FVector::ZeroVector :
                Aim.RotateVector(FVector(0,900*FMath::Cos(Angle),900*FMath::Sin(Angle)));
            if (!GetWorld()->LineTraceSingleByChannel(Hit,Eye,End+Offset,ECC_Visibility,Q)) continue;
            AActor* Target=Hit.GetActor();
            if (Target) ++Hits.FindOrAdd(Target);
            FX->Impact(W,Hit.ImpactPoint,Hit.ImpactNormal);
            if (W==WR::Lewis)
                Cue(W,IsTarget(Target) ? TEXT("hit_body") : Target && Target->ActorHasTag(TEXT("Water")) ?
                    TEXT("hit_water") : TEXT("hit"),&Hit.ImpactPoint);
        }
        bool Bull=false;
        for (auto& Pair:Hits)
        {
            Bull|=Pair.Key->ActorHasTag(TEXT("Bull"));
            Strike(W,Pair.Key,Pair.Key->GetActorLocation(),Pair.Value>=4 ? 2 : 1);
        }
        if (W==WR::Colt)
            UE_LOG(LogTemp,Display,TEXT("WR range shot frame=%d ammo=%d bull=%d"),Frame,Kit.Loaded[W],int32(Bull));
        return;
    }
    if (W==WR::Medusa)
    {
        FCollisionQueryParams Rays=Q;
        FVector Stop=End;
        // Pierce targets in the beam, never the scenery behind them.
        for (int I=0; I<16; ++I)
        {
            if (!GetWorld()->SweepSingleByChannel(Hit,Eye,End,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(12),Rays)) break;
            auto* Target=Hit.GetActor();
            FX->Impact(W,Hit.ImpactPoint,Hit.ImpactNormal);
            if (!IsTarget(Target)) { Stop=Hit.ImpactPoint; break; }
            Rays.AddIgnoredActor(Target);
            Strike(W,Target,Hit.ImpactPoint,2);
        }
        FX->Trail(W,Muzzle,Stop);
        return;
    }
    FVector TargetPoint=End;
    if (GetWorld()->LineTraceSingleByChannel(Hit,Eye,End,ECC_Visibility,Q)) TargetPoint=Hit.ImpactPoint;
    FVector Direction=(TargetPoint-Muzzle).GetSafeNormal();
    if (FVector::DotProduct(Direction,Forward)<.1) { Muzzle=Eye; Direction=Forward; }
    const double Speed=W==WR::Bow ? 6100 : W==WR::Fireball ? 2650 : W==WR::Mine ? 1120 : W==WR::Acid ? 2150 : 1850;
    FVector Velocity=Direction*Speed;
    if (W==WR::Mine || W==WR::Atomic) Velocity.Z+=W==WR::Mine ? 260 : 200;
    FFlight& F=Flights.AddDefaulted_GetRef();
    F.Type=W;
    F.Position=Muzzle;
    F.Velocity=Velocity;
    if (auto* Prop=Props.FindRef(W).Get())
    {
        auto* Part=NewObject<UStaticMeshComponent>(this);
        Part->SetStaticMesh(Prop);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetAbsolute(true,true,true);
        Part->SetWorldLocationAndRotation(Muzzle,Velocity.Rotation());
        Part->RegisterComponent();
        F.Prop=Part;
        if (W==WR::Fireball)
            F.Loop=UGameplayStatics::SpawnSoundAttached(Recording(W,TEXT("fly")),Part);
    }
}

void AWRRangePlayer::Detonate(WR::Weapon W,const FVector& Point,const FVector& Normal,AActor* Direct)
{
    FX->Impact(W,Point,Normal);
    if (W==WR::Bow || W==WR::Acid)
    {
        if (!IsTarget(Direct)) Cue(W,TEXT("hit_ground"),&Point);
        Strike(W,Direct,Point,W==WR::Bow ? 3 : 4);
        return;
    }
    if (W==WR::Fireball)
        Cue(W,Direct && Direct->ActorHasTag(TEXT("Water")) ? TEXT("hit_water") : TEXT("hit"),&Point);
    else Cue(W,TEXT("explode"),&Point);

    const double Radius=W==WR::Atomic ? 304.8 : W==WR::Mine ? 325 : 420;
    const int32 Power=W==WR::Atomic ? 8 : 4;
    // Test line of sight against solid level geometry before applying splash.
    auto Victims=NearbyTargets(this,Point,Radius);
    if (IsTarget(Direct)) Victims.AddUnique(Direct);
    for (auto* Target:Victims)
    {
        if (Target!=Direct)
        {
            FCollisionQueryParams Query(NAME_None,false,this);
            Query.AddIgnoredActor(Target);
            if (GetWorld()->LineTraceTestByChannel(Point+Normal*5,Target->GetActorLocation(),ECC_Visibility,Query)) continue;
        }
        Strike(W,Target,Point,Power);
    }
}

void AWRRangePlayer::AdvanceFlights(float Dt)
{
    const FCollisionQueryParams Q(NAME_None,false,this);
    for (int32 I=Flights.Num()-1; I>=0; --I)
    {
        FFlight& F=Flights[I];
        bool Done=false;
        if (F.Planted)
        {
            for (auto* Target:NearbyTargets(this,F.Position,180))
            {
                FCollisionQueryParams Query=Q;
                Query.AddIgnoredActor(Target);
                if (GetWorld()->LineTraceTestByChannel(F.Position,Target->GetActorLocation(),ECC_Visibility,Query)) continue;
                Detonate(F.Type,F.Position,FVector::UpVector,Target);
                Done=true;
                break;
            }
        }
        else
        {
            F.Age+=Dt;
            const bool Bomb=F.Type==WR::Mine;
            const FVector Gravity(0,0,(Bomb || F.Type==WR::Atomic) ? GetWorld()->GetGravityZ() : 0);
            const FVector End=F.Position+(F.Velocity+Gravity*(.5*Dt))*Dt;
            F.Velocity+=Gravity*Dt;
            FHitResult Hit;
            const bool Block=GetWorld()->SweepSingleByChannel(Hit,F.Position,End,FQuat::Identity,
                ECC_Visibility,FCollisionShape::MakeSphere(Bomb ? 6 : 3),Q);
            FX->Trail(F.Type,F.Position,Block ? Hit.Location : End);
            F.Position=Block ? Hit.Location : End;
            if (Block && Bomb && !IsTarget(Hit.GetActor()))
            {
                Cue(F.Type,TEXT("fall"),&F.Position);
                if (Hit.ImpactNormal.Z>.5) F.Planted=true;
                else F.Velocity=F.Velocity.MirrorByVector(Hit.ImpactNormal)*.38;
                F.Position+=Hit.ImpactNormal*2;
            }
            else if (Block)
            {
                Detonate(F.Type,Hit.ImpactPoint,Hit.ImpactNormal,Hit.GetActor());
                Done=true;
            }
            if (F.Age>8 && !F.Planted) Done=true;
            if (F.Prop.IsValid())
                F.Prop->SetWorldLocationAndRotation(F.Position,F.Planted ? FRotator::ZeroRotator :
                    F.Velocity.Rotation()+FRotator(0,0,F.Age*(Bomb ? 450 : 120)));
        }
        if (Done)
        {
            if (F.Loop.IsValid()) F.Loop->Stop();
            if (F.Prop.IsValid()) F.Prop->DestroyComponent();
            Flights.RemoveAtSwap(I);
        }
    }
}
