#include "WRRange.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundBase.h"
#include "WRMinotaur.h"

void AWRRangePlayer::LoadCrossbow()
{
    if (!FPackageName::DoesPackageExist(TEXT("/Game/Reference/Crossbow76/SK_FP"))) return;
    auto* Model = LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Reference/Crossbow76/SK_FP.SK_FP"));
    if (!Model) return;
    for (const TCHAR* Name : {TEXT("IDLE"),TEXT("RUN"),TEXT("SHOOT"),
                              TEXT("RECHARGE"),TEXT("TAKE_OFF"),TEXT("PUT_ON"),
                              TEXT("FORCE_RECHARGE"),TEXT("PREPARE_TO_SHOOT"),TEXT("TAKE_OFF_EMPTY")})
    {
        const FString Path = FString::Printf(TEXT("/Game/Reference/Crossbow76/SK_FPArmature_%s.SK_FPArmature_%s"),Name,Name);
        auto* Anim = LoadObject<UAnimSequence>(nullptr,*Path);
        if (!Anim || Anim->GetSkeleton()!=Model->GetSkeleton()) return;
        BowClips.Add(Anim);
    }
    for (const TCHAR* Name : {TEXT("shoot"),TEXT("shoot_last"),TEXT("reload"),TEXT("recharge"),
                              TEXT("force_recharge"),TEXT("zoom"),TEXT("appear"),TEXT("hit_ground")})
    {
        FString Path = FString::Printf(TEXT("/Game/Reference/Crossbow76/wpn_crossbow_%s.wpn_crossbow_%s"),Name,Name);
        auto* Cue = LoadObject<USoundBase>(nullptr,*Path);
        if (!Cue) return;
        BowSounds.Add(Cue);
    }
    CrossbowModel = Model;
}

void AWRRangePlayer::PlayBow(EBow Next)
{
    BowTime = 0;
    Bow = Next;
    Arms->SetAnimation(BowClips[int32(Next)]);
    Arms->Stop();
    if (Next==EBow::Raise) UGameplayStatics::PlaySound2D(this,BowSounds[6]);
    if (Next==EBow::Cock) UGameplayStatics::PlaySound2D(this,BowSounds[2]);
    if (Next==EBow::Replace) UGameplayStatics::PlaySound2D(this,BowSounds[3]);
    if (Next==EBow::Refill) UGameplayStatics::PlaySound2D(this,BowSounds[4]);
    if (Next!=EBow::Release) return;

    --Bolts;
    SinceShot = 0;
    UGameplayStatics::PlaySound2D(this,BowSounds[Bolts ? 0 : 1]);
    // Range-only hit test until the separate projectile template is integrated.
    const FVector Origin = Camera->GetComponentLocation();
    const FVector End = Origin + Controller->GetControlRotation().Vector()*20000;
    FHitResult Hit;
    bHit = GetWorld()->LineTraceSingleByChannel(Hit,Origin,End,ECC_Visibility,
        FCollisionQueryParams(NAME_None,false,this));
    if (!bHit) return;
    Impact = Hit.ImpactPoint;
    AActor* Target = Hit.GetActor();
    if (Enemy && Target==Enemy) Enemy->Bullet();
    else
    {
        UGameplayStatics::PlaySoundAtLocation(this,BowSounds[7],Impact);
        if (Target && Target->ActorHasTag(TEXT("Bull"))) Target->Destroy();
    }
}

void AWRRangePlayer::TickBow(float Dt,bool Attack,bool ReloadPressed,bool AimHeld)
{
    // Durations from pwp_crb in EBow order, independent of FBX sample rate.
    constexpr float Seconds[] = {2.f,1.f,.166f,3.166f,.63f,1.43f,1.666f,1.4f,.63f};
    const float Span = Seconds[int32(Bow)];
    BowTime += Dt;
    SinceShot += Dt;
    if (ReloadPressed && Bolts<BoltCapacity) bPendingReload = true;
    if (BowTime>=Span)
    {
        if (Bow==EBow::Lower || Bow==EBow::LowerEmpty)
        {
            Bow = EBow::Off;
            bPendingReload = false;
            Arms->SetSkeletalMeshAsset(ColtModel);
            PlayClip(Idle);
            return;
        }
        if (Bow==EBow::Release)
        {
            if (Bolts) PlayBow(EBow::Cock);
            else PlayBow(WantedWeapon==5 ? EBow::Replace : EBow::LowerEmpty);
        }
        else if (Bow==EBow::Rest || Bow==EBow::Move) BowTime = FMath::Fmod(BowTime,Span);
        else
        {
            if (Bow==EBow::Refill || Bow==EBow::Replace)
            {
                Bolts = BoltCapacity;
                bPendingReload = false;
            }
            PlayBow(EBow::Rest);
        }
    }
    if (Bow==EBow::Rest || Bow==EBow::Move)
    {
        const bool Moving = GetVelocity().SizeSquared2D()>100;
        if (WantedWeapon!=5) PlayBow(Bolts ? EBow::Lower : EBow::LowerEmpty);
        else if (!Bolts) PlayBow(EBow::Replace);
        else if (bPendingReload) PlayBow(EBow::Refill);
        else if (Attack) PlayBow(EBow::Release);
        else if (Moving && Bow==EBow::Rest) PlayBow(EBow::Move);
        else if (!Moving && Bow==EBow::Move) PlayBow(EBow::Rest);
    }
    const bool Zoom = AimHeld && WantedWeapon==5 &&
        (Bow==EBow::Rest || Bow==EBow::Move || Bow==EBow::Release);
    if (Zoom!=bBowZoom)
    {
        bBowZoom = Zoom;
        Camera->SetFieldOfView(Zoom ? BaseFov*.5f : BaseFov);
        if (Zoom) UGameplayStatics::PlaySound2D(this,BowSounds[5]);
    }
    const int32 Index = int32(Bow);
    // Step visibility switches on exact source frames to avoid interpolating
    // hidden projectiles and the reloading hand through the camera.
    const float Length = BowClips[Index]->GetPlayLength();
    const float Time = FMath::RoundToFloat(60*Length*BowTime/Seconds[Index])/60.f;
    Arms->SetPosition(Time,false);
}
