#include "WRRange.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/AudioComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundBase.h"

void AWRRangePlayer::LoadMinigunPreview()
{
    if (!FPackageName::DoesPackageExist(TEXT("/Game/Reference/Minigun78/SK_FP"))) return;
    auto* Model = LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Reference/Minigun78/SK_FP.SK_FP"));
    if (!Model) return;
    for (const TCHAR* Name : {TEXT("IDLE"),TEXT("RUN"),TEXT("START_SHOOT"),TEXT("SHOOT"),
                              TEXT("STOP_SHOOT"),TEXT("RECHARGE"),TEXT("TAKE_OFF"),TEXT("PUT_ON"),
                              TEXT("SHELLS_FINISHED"),TEXT("FORCE_RECHARGE")})
    {
        const FString Path = FString::Printf(TEXT("/Game/Reference/Minigun78/SK_FPArmature_%s.SK_FPArmature_%s"),Name,Name);
        auto* ClipAsset = LoadObject<UAnimSequence>(nullptr,*Path);
        if (!ClipAsset || ClipAsset->GetSkeleton()!=Model->GetSkeleton()) return;
        MinigunPreviewClips.Add(ClipAsset);
    }
    for (const TCHAR* Name : {TEXT("start_shoot"),TEXT("shoot"),TEXT("stop_shoot"),TEXT("recharge")})
    {
        const FString Path = FString::Printf(TEXT("/Game/Reference/Minigun78/wpn_minigun_%s.wpn_minigun_%s"),Name,Name);
        auto* Cue = LoadObject<USoundBase>(nullptr,*Path);
        if (!Cue) return;
        MinigunPreviewSounds.Add(Cue);
    }
    MinigunPreviewModel = Model;
}

void AWRRangePlayer::PlayMinigunPreview(EMinigunPreview Next)
{
    check(Next!=EMinigunPreview::Off);
    MngPreview = Next;
    MngPreviewTime = 0;
    Arms->SetAnimation(MinigunPreviewClips[int32(Next)]);
    Arms->Stop();
    Arms->SetPosition(0,false);
    int32 Cue = INDEX_NONE;
    if (Next==EMinigunPreview::Begin) Cue=0;
    else if (Next==EMinigunPreview::Loop) Cue=1;
    else if (Next==EMinigunPreview::End) Cue=2;
    else if (Next==EMinigunPreview::Inspect) Cue=3;
    if (IsValid(MinigunAudio) && MinigunAudio->IsPlaying())
        MinigunAudio->FadeOut(.025f,0.f);
    MinigunAudio = Cue==INDEX_NONE ? nullptr :
        UGameplayStatics::SpawnSound2D(this,MinigunPreviewSounds[Cue]);
}

void AWRRangePlayer::TickMinigunPreview(float Dt,bool Animate,bool Inspect)
{
    // Visual-only playback of imported source animation timings.
    // No damage, targeting, ammo simulation or gameplay effects.
    constexpr float Seconds[] = {1.996f,1.f,.5f,.1f,.833f,2.833f,.966f,.966f,.16f,2.86f};
    MngPreviewTime += Dt;
    SinceShot += Dt;
    if (MngPreviewTime>=Seconds[int32(MngPreview)])
    {
        if (MngPreview==EMinigunPreview::Lower)
        {
            MngPreview = EMinigunPreview::Off;
            Arms->SetSkeletalMeshAsset(ColtModel);
            PlayClip(Idle);
            return;
        }
        if (MngPreview==EMinigunPreview::Begin)
            PlayMinigunPreview(Animate && WantedWeapon==9 ? EMinigunPreview::Loop : EMinigunPreview::End);
        else if (MngPreview==EMinigunPreview::Loop)
        {
            if (Animate && WantedWeapon==9)
                MngPreviewTime = FMath::Fmod(MngPreviewTime,Seconds[int32(MngPreview)]);
            else PlayMinigunPreview(EMinigunPreview::End);
        }
        else if (MngPreview==EMinigunPreview::Rest || MngPreview==EMinigunPreview::Move)
            MngPreviewTime = FMath::Fmod(MngPreviewTime,Seconds[int32(MngPreview)]);
        else PlayMinigunPreview(EMinigunPreview::Rest);
    }
    if (MngPreview==EMinigunPreview::Rest || MngPreview==EMinigunPreview::Move)
    {
        EMinigunPreview Next = GetVelocity().SizeSquared2D()>100 ? EMinigunPreview::Move : EMinigunPreview::Rest;
        if (WantedWeapon!=9) Next = EMinigunPreview::Lower;
        else if (Inspect) Next = EMinigunPreview::Inspect;
        else if (Animate) Next = EMinigunPreview::Begin;
        if (Next!=MngPreview) PlayMinigunPreview(Next);
    }
    // One sound spans several visual cycles. Restart it only when it ends.
    if (MngPreview==EMinigunPreview::Loop && Animate && WantedWeapon==9 &&
        (!IsValid(MinigunAudio) || !MinigunAudio->IsPlaying()))
        MinigunAudio = UGameplayStatics::SpawnSound2D(this,MinigunPreviewSounds[1]);
    const int32 Index = int32(MngPreview);
    const float Length = MinigunPreviewClips[Index]->GetPlayLength();
    const float Time = FMath::RoundToFloat(60.f*Length*MngPreviewTime/Seconds[Index])/60.f;
    Arms->SetPosition(FMath::Clamp(Time,0.f,Length),false);
}
