#include "WRRange.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundBase.h"
#include "WRMinotaur.h"

void AWRRangePlayer::LoadShovel()
{
    if (!FPackageName::DoesPackageExist(TEXT("/Game/Reference/Shovel73/SK_FP"))) return;
    ColtModel = Arms->GetSkeletalMeshAsset();
    auto* Model = LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Reference/Shovel73/SK_FP.SK_FP"));
    if (!Model) return;
    for (const TCHAR* Name : {TEXT("IDLE"),TEXT("RUN"),TEXT("SHOOT"),TEXT("TAKE_OFF"),TEXT("PUT_ON")})
    {
        FString Path = FString::Printf(TEXT("/Game/Reference/Shovel73/SK_FPArmature_%s.SK_FPArmature_%s"),Name,Name);
        auto* Anim = LoadObject<UAnimSequence>(nullptr,*Path);
        if (!Anim || Anim->GetSkeleton()!=Model->GetSkeleton()) return;
        ShovelClips.Add(Anim);
    }
    for (const TCHAR* Name : {TEXT("swipe"),TEXT("hit_body"),TEXT("hit_wall")})
    {
        FString Path = FString::Printf(TEXT("/Game/Reference/Shovel73/wpn_shovel_%s.wpn_shovel_%s"),Name,Name);
        ShovelSounds.Add(LoadObject<USoundBase>(nullptr,*Path));
    }
    ShovelModel = Model;
}

void AWRRangePlayer::PlayShovel(EShovel Next)
{
    ShovelTime = 0;
    Shovel = Next;
    Arms->SetAnimation(ShovelClips[int32(Next)]);
    Arms->Stop();
    if (Next==EShovel::Swing) UGameplayStatics::PlaySound2D(this,ShovelSounds[0]);
}

void AWRRangePlayer::TickShovel(float Dt,bool Attack,bool Lower)
{
    // Durations from pwp_svl. Contact window and reach are provisional.
    constexpr float Seconds[] = {2,1,.7f,.43f,.43f};
    const float Previous = ShovelTime;
    ShovelTime += Dt;
    if (Shovel==EShovel::Swing && Previous<.35f && ShovelTime>=.35f)
    {
        FHitResult Hit;
        const FVector Start = Camera->GetComponentLocation();
        const FVector End = Start+Controller->GetControlRotation().Vector()*185;
        if (GetWorld()->SweepSingleByChannel(Hit,Start,End,FQuat::Identity,ECC_Visibility,
            FCollisionShape::MakeSphere(12),FCollisionQueryParams(NAME_None,false,this)))
        {
            const bool Body = Enemy && Hit.GetActor()==Enemy;
            if (Body) Enemy->Bullet();
            else if (Hit.GetActor() && Hit.GetActor()->ActorHasTag(TEXT("Bull"))) Hit.GetActor()->Destroy();
            UGameplayStatics::PlaySound2D(this,ShovelSounds[Body ? 1 : 2]);
        }
    }
    if (ShovelTime>=Seconds[int32(Shovel)])
    {
        if (Shovel==EShovel::Lower)
        {
            Shovel = EShovel::Off;
            Arms->SetSkeletalMeshAsset(ColtModel);
            PlayClip(Idle);
            return;
        }
        if (Shovel==EShovel::Swing || Shovel==EShovel::Raise) PlayShovel(EShovel::Rest);
        else ShovelTime = FMath::Fmod(ShovelTime,Seconds[int32(Shovel)]);
    }
    if (Shovel==EShovel::Rest || Shovel==EShovel::Move)
    {
        EShovel Next = GetVelocity().SizeSquared2D()>100 ? EShovel::Move : EShovel::Rest;
        if (Lower) Next = EShovel::Lower;
        else if (Attack) Next = EShovel::Swing;
        if (Next!=Shovel) PlayShovel(Next);
    }
    int32 Index = int32(Shovel);
    Arms->SetPosition(ShovelClips[Index]->GetPlayLength()*ShovelTime/Seconds[Index],false);
}
