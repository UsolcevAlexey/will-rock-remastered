#include "WRRange.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundBase.h"

void AWRRangePlayer::LoadAcidPreview()
{
    const FString Base = TEXT("/Game/Reference/Acid80/");
    if (!FPackageName::DoesPackageExist(Base+TEXT("SK_FP"))) return;
    auto* Model = LoadObject<USkeletalMesh>(nullptr,*(Base+TEXT("SK_FP.SK_FP")));
    if (!Model) return;
    for (const TCHAR* Name : {TEXT("IDLE"),TEXT("RUN"),TEXT("SHOOT"),TEXT("TAKE_OFF"),TEXT("PUT_ON"),
                              TEXT("RECHARGE"),TEXT("FORCE_RECHARGE"),TEXT("TAKE_OFF_EMPTY")})
    {
        const FString Asset = FString(TEXT("SK_FPArmature_"))+Name;
        auto* Sequence = LoadObject<UAnimSequence>(nullptr,*(Base+Asset+TEXT(".")+Asset));
        if (!Sequence || Sequence->GetSkeleton()!=Model->GetSkeleton() ||
            Sequence->GetPlayLength()<=0 || Sequence->RateScale<=0) return;
        AcidPreviewClips.Add(Sequence);
    }
    for (const TCHAR* Name : {TEXT("shoot"),TEXT("recharge"),TEXT("force_recharge")})
    {
        const FString Asset = FString(TEXT("wpn_acidgun_"))+Name;
        auto* Recording = LoadObject<USoundBase>(nullptr,*(Base+Asset+TEXT(".")+Asset));
        if (!Recording) return;
        AcidPreviewSounds.Add(Recording);
    }
    AcidPreviewModel = Model;
}

void AWRRangePlayer::PlayAcidPreview(EAcidPreview State)
{
    check(State!=EAcidPreview::Off);
    AcidPreview = State;
    AcidTime = 0;
    Arms->SetAnimation(AcidPreviewClips[int32(State)]);
    Arms->Stop();
    Arms->SetPosition(0,false);
    int32 Cue = INDEX_NONE;
    if (State==EAcidPreview::Action) Cue=0;
    if (State==EAcidPreview::Reload) Cue=1;
    if (State==EAcidPreview::ForceReload) Cue=2;
    if (Cue!=INDEX_NONE) UGameplayStatics::PlaySound2D(this,AcidPreviewSounds[Cue]);
}

void AWRRangePlayer::TickAcidPreview(float Dt,bool Animate,bool ReloadRequested,bool Alternate)
{
    // The imported rate scale maps samples at 60 Hz to original clip durations.
    // This preview plays the local recording without simulating a world event.
    using EState = EAcidPreview;
    const auto* Sequence = AcidPreviewClips[int32(AcidPreview)].Get();
    const float Length = Sequence->GetPlayLength();
    AcidTime += Dt*Sequence->RateScale;
    SinceShot += Dt;
    if (AcidTime>=Length && (AcidPreview==EState::Lower || AcidPreview==EState::LowerEmpty))
    {
        AcidPreview = EState::Off;
        Arms->SetSkeletalMeshAsset(ColtModel);
        PlayClip(Idle);
        return;
    }
    if (AcidPreview==EState::Rest || AcidPreview==EState::Move || AcidTime>=Length)
    {
        EState Next = GetVelocity().SizeSquared2D()>100 ? EState::Move : EState::Rest;
        if (WantedWeapon!=7) Next = Alternate ? EState::LowerEmpty : EState::Lower;
        else if (ReloadRequested) Next = Alternate ? EState::ForceReload : EState::Reload;
        else if (Animate) Next = EState::Action;
        if (Next!=AcidPreview || (Next==EState::Action && AcidTime>=Length))
        {
            PlayAcidPreview(Next);
            return;
        }
        AcidTime = FMath::Fmod(AcidTime,Length);
    }
    Arms->SetPosition(FMath::Min(Length,FMath::RoundToFloat(AcidTime*60.f)/60.f),false);
}
