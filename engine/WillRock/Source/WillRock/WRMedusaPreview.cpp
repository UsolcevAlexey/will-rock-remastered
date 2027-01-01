#include "WRRange.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Sound/SoundBase.h"

void AWRRangePlayer::LoadMedusaPreview()
{
    // The legacy model is a study of MDG, never a separate campaign slot.
    const bool bLegacy = FParse::Param(FCommandLine::Get(),TEXT("WRNuke83"));
    const FString Base = bLegacy ? TEXT("/Game/Reference/Nuke83/") : TEXT("/Game/Reference/Medusa81/");
    if (!FPackageName::DoesPackageExist(Base+TEXT("SK_FP"))) return;
    auto* Model = LoadObject<USkeletalMesh>(nullptr,*(Base+TEXT("SK_FP.SK_FP")));
    if (!Model) return;
    for (const TCHAR* Name : {TEXT("IDLE"),TEXT("RUN"),TEXT("SHOOT"),TEXT("TAKE_OFF"),TEXT("PUT_ON"),
                              TEXT("RECHARGE"),TEXT("IDLE_1")})
    {
        const FString Asset = FString(TEXT("SK_FPArmature_"))+Name;
        auto* Sequence = LoadObject<UAnimSequence>(nullptr,*(Base+Asset+TEXT(".")+Asset));
        if (!Sequence || Sequence->GetSkeleton()!=Model->GetSkeleton() ||
            Sequence->GetPlayLength()<=0 || Sequence->RateScale<=0) return;
        MedusaPreviewClips.Add(Sequence);
    }
    for (const TCHAR* Name : {TEXT("shoot"),TEXT("recharge")})
    {
        const FString Asset = FString(TEXT("wpn_medusa_gun_"))+Name;
        auto* Recording = LoadObject<USoundBase>(nullptr,*(Base+Asset+TEXT(".")+Asset));
        if (!Recording) return;
        MedusaPreviewSounds.Add(Recording);
    }
    MedusaPreviewModel = Model;
}

void AWRRangePlayer::PlayMedusaPreview(EMedusaPreview State)
{
    check(State!=EMedusaPreview::Off);
    MedusaPreview = State;
    MedusaTime = 0;
    Arms->SetAnimation(MedusaPreviewClips[int32(State)]);
    Arms->Stop();
    Arms->SetPosition(0,false);
    int32 Cue = INDEX_NONE;
    if (State==EMedusaPreview::Action) Cue=0;
    if (State==EMedusaPreview::Reload) Cue=1;
    if (Cue!=INDEX_NONE) UGameplayStatics::PlaySound2D(this,MedusaPreviewSounds[Cue]);
}

void AWRRangePlayer::TickMedusaPreview(float Dt,bool Animate,bool ReloadRequested)
{
    // The imported rate scale maps samples at 60 Hz to original clip durations.
    // This preview plays the local recording without simulating a world event.
    using EState = EMedusaPreview;
    const auto* Sequence = MedusaPreviewClips[int32(MedusaPreview)].Get();
    const float Length = Sequence->GetPlayLength();
    MedusaTime += Dt*Sequence->RateScale;
    SinceShot += Dt;
    if (MedusaTime>=Length && MedusaPreview==EState::Lower)
    {
        MedusaPreview = EState::Off;
        Arms->SetSkeletalMeshAsset(ColtModel);
        PlayClip(Idle);
        return;
    }
    const bool Still = MedusaPreview==EState::Rest || MedusaPreview==EState::AlternateIdle;
    if (Still || MedusaPreview==EState::Move || MedusaTime>=Length)
    {
        EState Next = GetVelocity().SizeSquared2D()>100 ? EState::Move : EState::Rest;
        if (WantedWeapon!=8) Next = EState::Lower;
        else if (ReloadRequested) Next = EState::Reload;
        else if (Animate) Next = EState::Action;
        else if (Still && Next==EState::Rest)
        {
            Next = MedusaPreview;
            if (MedusaTime>=Length)
                Next = MedusaPreview==EState::Rest ? EState::AlternateIdle : EState::Rest;
        }
        if (Next!=MedusaPreview || (Next==EState::Action && MedusaTime>=Length))
        {
            PlayMedusaPreview(Next);
            return;
        }
        MedusaTime = FMath::Fmod(MedusaTime,Length);
    }
    Arms->SetPosition(FMath::Min(Length,FMath::RoundToFloat(MedusaTime*60.f)/60.f),false);
}
