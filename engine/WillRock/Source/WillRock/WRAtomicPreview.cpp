#include "WRRange.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundBase.h"

void AWRRangePlayer::LoadAtomicPreview()
{
    const FString Base = TEXT("/Game/Reference/Atomic82/");
    if (!FPackageName::DoesPackageExist(Base+TEXT("SK_FP"))) return;
    auto* Model = LoadObject<USkeletalMesh>(nullptr,*(Base+TEXT("SK_FP.SK_FP")));
    if (!Model) return;
    for (const TCHAR* Name : {TEXT("IDLE"),TEXT("RUN"),TEXT("SHOOT"),TEXT("TAKE_OFF"),TEXT("PUT_ON"),
                              TEXT("RECHARGE"),TEXT("FORCE_RECHARGE"),TEXT("LOAD_ROCKET"),
                              TEXT("TAKE_OFF_EMPTY"),TEXT("PREPARE_TO_SHOOT"),TEXT("WAITING_TO_SHOOT")})
    {
        const FString Asset = FString(TEXT("SK_FPArmature_"))+Name;
        auto* Sequence = LoadObject<UAnimSequence>(nullptr,*(Base+Asset+TEXT(".")+Asset));
        if (!Sequence || Sequence->GetSkeleton()!=Model->GetSkeleton() ||
            Sequence->GetPlayLength()<=0 || Sequence->RateScale<=0) return;
        AtomicPreviewClips.Add(Sequence);
    }
    for (const TCHAR* Name : {TEXT("shoot"),TEXT("recharge_1"),TEXT("recharge_2"),TEXT("force_recharge")})
    {
        const FString Asset = FString(TEXT("wpn_atomicgun_"))+Name;
        auto* Recording = LoadObject<USoundBase>(nullptr,*(Base+Asset+TEXT(".")+Asset));
        if (!Recording) return;
        AtomicPreviewSounds.Add(Recording);
    }
    AtomicPreviewModel = Model;
}

void AWRRangePlayer::PlayAtomicPreview(EAtomicPreview State)
{
    check(State!=EAtomicPreview::Off);
    AtomicPreview = State;
    AtomicTime = 0;
    Arms->SetAnimation(AtomicPreviewClips[int32(State)]);
    Arms->Stop();
    Arms->SetPosition(0,false);
    if (State==EAtomicPreview::Reload) UGameplayStatics::PlaySound2D(this,AtomicPreviewSounds[1]);
    if (State==EAtomicPreview::ForceReload) UGameplayStatics::PlaySound2D(this,AtomicPreviewSounds[3]);
}

void AWRRangePlayer::TickAtomicPreview(float Dt,bool Animate,bool ReloadRequested,bool Alternate)
{
    using EState = EAtomicPreview;
    const auto* Sequence = AtomicPreviewClips[int32(AtomicPreview)].Get();
    const float Length = Sequence->GetPlayLength();
    const float Previous = AtomicTime;
    AtomicTime += Dt*Sequence->RateScale;
    SinceShot += Dt;
    // Cue positions follow the visible release and seating keys in the source.
    const auto Crossed = [Previous,this](int32 Key)
    {
        return Previous<Key/60.f && AtomicTime>=Key/60.f;
    };
    if (AtomicPreview==EState::Action && Crossed(4))
        UGameplayStatics::PlaySound2D(this,AtomicPreviewSounds[0]);
    if (AtomicPreview==EState::Reload && Crossed(75))
        UGameplayStatics::PlaySound2D(this,AtomicPreviewSounds[2]);

    const bool Finished = AtomicTime>=Length;
    if (Finished && (AtomicPreview==EState::Lower || AtomicPreview==EState::LowerEmpty))
    {
        AtomicPreview = EState::Off;
        Arms->SetSkeletalMeshAsset(ColtModel);
        PlayClip(Idle);
        return;
    }
    const bool Charging = AtomicPreview==EState::Wait || (AtomicPreview==EState::Prepare && Finished);
    if (Charging || Finished || AtomicPreview==EState::Rest || AtomicPreview==EState::Move)
    {
        EState Next = GetVelocity().SizeSquared2D()>100 ? EState::Move : EState::Rest;
        if (WantedWeapon!=11) Next = Alternate ? EState::LowerEmpty : EState::Lower;
        else if (ReloadRequested) Next = Alternate ? EState::ForceReload : EState::Reload;
        else if (Charging) Next = Animate ? EState::Wait : EState::Action;
        else if (AtomicPreview==EState::Action) Next = EState::Feed;
        else if (Animate) Next = EState::Prepare;
        if (Next!=AtomicPreview || (Finished && (Next==EState::Reload || Next==EState::ForceReload)))
        {
            PlayAtomicPreview(Next);
            return;
        }
        AtomicTime = FMath::Fmod(AtomicTime,Length);
    }
    Arms->SetPosition(FMath::Min(Length,FMath::RoundToFloat(AtomicTime*60.f)/60.f),false);
}
