#include "WRRange.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundBase.h"

void AWRRangePlayer::LoadBazookaPreview()
{
    const FString Base = TEXT("/Game/Reference/Bazooka79/");
    if (!FPackageName::DoesPackageExist(Base+TEXT("SK_FP"))) return;
    auto* Model = LoadObject<USkeletalMesh>(nullptr,*(Base+TEXT("SK_FP.SK_FP")));
    if (!Model) return;
    for (const TCHAR* Name : {TEXT("IDLE"),TEXT("RUN"),TEXT("SHOOT"),TEXT("TAKE_OFF"),TEXT("PUT_ON")})
    {
        const FString Asset = FString(TEXT("SK_FPArmature_"))+Name;
        auto* Sequence = LoadObject<UAnimSequence>(nullptr,*(Base+Asset+TEXT(".")+Asset));
        if (!Sequence || Sequence->GetSkeleton()!=Model->GetSkeleton() ||
            Sequence->GetPlayLength()<=0 || Sequence->RateScale<=0) return;
        BazookaPreviewClips.Add(Sequence);
    }
    BazookaPreviewCue = LoadObject<USoundBase>(nullptr,*(Base+TEXT("wpn_basooka_shoot.wpn_basooka_shoot")));
    if (BazookaPreviewCue) BazookaPreviewModel = Model;
}

void AWRRangePlayer::PlayBazookaPreview(EBazookaPreview State)
{
    check(State!=EBazookaPreview::Off);
    BskPreview = State;
    BskTime = 0;
    Arms->SetAnimation(BazookaPreviewClips[int32(State)]);
    Arms->Stop();
    Arms->SetPosition(0,false);
    if (State==EBazookaPreview::Action)
        UGameplayStatics::PlaySound2D(this,BazookaPreviewCue);
}

void AWRRangePlayer::TickBazookaPreview(float Dt,bool Animate)
{
    // The imported rate scale maps samples at 60 Hz to original clip durations.
    // This preview plays the local recording without simulating a world event.
    using EState = EBazookaPreview;
    const auto* Sequence = BazookaPreviewClips[int32(BskPreview)].Get();
    const float Length = Sequence->GetPlayLength();
    BskTime += Dt*Sequence->RateScale;
    SinceShot += Dt;
    if (BskTime>=Length && BskPreview==EState::Lower)
    {
        BskPreview = EState::Off;
        Arms->SetSkeletalMeshAsset(ColtModel);
        PlayClip(Idle);
        return;
    }
    if (BskPreview==EState::Rest || BskPreview==EState::Move || BskTime>=Length)
    {
        EState Next = GetVelocity().SizeSquared2D()>100 ? EState::Move : EState::Rest;
        if (WantedWeapon!=6) Next = EState::Lower;
        else if (Animate) Next = EState::Action;
        if (Next!=BskPreview || (Next==EState::Action && BskTime>=Length))
        {
            PlayBazookaPreview(Next);
            return;
        }
        BskTime = FMath::Fmod(BskTime,Length);
    }
    Arms->SetPosition(FMath::Min(Length,FMath::RoundToFloat(BskTime*60.f)/60.f),false);
}
