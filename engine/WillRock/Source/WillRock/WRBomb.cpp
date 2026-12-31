#include "WRRange.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundBase.h"
#include "WRMinotaur.h"

void AWRRangePlayer::LoadBomb()
{
    if (!FPackageName::DoesPackageExist(TEXT("/Game/Reference/Bomb77/SK_FP"))) return;
    auto* Model = LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Reference/Bomb77/SK_FP.SK_FP"));
    if (!Model) return;
    for (const TCHAR* Name : {TEXT("IDLE"),TEXT("RUN"),TEXT("SHOOT"),
                              TEXT("TAKE_OFF"),TEXT("PUT_ON"),TEXT("RECHARGE"),TEXT("TAKE_OFF_EMPTY")})
    {
        const FString Path = FString::Printf(TEXT("/Game/Reference/Bomb77/SK_FPArmature_%s.SK_FPArmature_%s"),Name,Name);
        auto* Anim = LoadObject<UAnimSequence>(nullptr,*Path);
        if (!Anim || Anim->GetSkeleton()!=Model->GetSkeleton()) return;
        BombClips.Add(Anim);
    }
    for (const TCHAR* Name : {TEXT("shoot"),TEXT("fall"),TEXT("explode")})
    {
        FString Path = FString::Printf(TEXT("/Game/Reference/Bomb77/wpn_bomb_%s.wpn_bomb_%s"),Name,Name);
        auto* Cue = LoadObject<USoundBase>(nullptr,*Path);
        if (!Cue) return;
        BombSounds.Add(Cue);
    }
    auto* Prop = LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Reference/Bomb77/SM_Thrown.SM_Thrown"));
    if (!Prop) return;
    ThrownBomb = NewObject<UStaticMeshComponent>(this);
    ThrownBomb->SetStaticMesh(Prop);
    ThrownBomb->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    ThrownBomb->SetVisibility(false);
    ThrownBomb->SetAbsolute(true,true,true);
    ThrownBomb->RegisterComponent();
    BombModel = Model;
}

void AWRRangePlayer::PlayBomb(EBomb Next)
{
    check(Next!=EBomb::Off);
    Bomb = Next;
    BombTime = 0;
    Arms->SetAnimation(BombClips[int32(Next)]);
    Arms->Stop();
    Arms->SetPosition(0,false);
}

void AWRRangePlayer::ReleaseBomb()
{
    if (!BombCount || !ThrownBomb) return;
    --BombCount;
    UGameplayStatics::PlaySound2D(this,BombSounds[0]);

    // Local visual-only range prop. This is a scripted game animation,
    // not a simulation of the original unverified campaign mechanics.
    // The exported bones store pose deltas around the common mesh origin.
    // Use the evaluated shell center on the final visible frame (Blender Y reversed).
    const FVector ReleaseCenter(8.74685,14.44942,23.51067);
    BombOrigin = Arms->GetComponentTransform().TransformPosition(ReleaseCenter);
    BombTravel = Camera->GetForwardVector()*320.f;
    FlightTime = 0;
    ThrownBomb->SetWorldLocation(BombOrigin);
    ThrownBomb->SetVisibility(true);
}

void AWRRangePlayer::TickThrownBomb(float Dt)
{
    BurstAge += Dt;
    if (!ThrownBomb || !ThrownBomb->IsVisible()) return;
    constexpr float VisualSpan = .85f;
    FlightTime = FMath::Min(FlightTime+Dt,VisualSpan);
    const float T = FlightTime/VisualSpan;
    const FVector Position = BombOrigin + BombTravel*T +
        FVector(0,0,56.f*FMath::Sin(PI*T));
    ThrownBomb->SetWorldLocation(Position);
    ThrownBomb->SetWorldRotation(FRotator(0,0,360*T));
    if (T>=1.f)
    {
        ThrownBomb->SetVisibility(false);
        BurstPosition = Position;
        BurstAge = 0;
        UGameplayStatics::PlaySoundAtLocation(this,BombSounds[1],Position);
        UGameplayStatics::PlaySoundAtLocation(this,BombSounds[2],Position);
    }
}

void AWRRangePlayer::TickBomb(float Dt,bool Attack)
{
    // Source pwp_bmb clip durations; the held prop becomes invisible at
    // source frame 179 (SHOOT begins at 120). Cue and world effects are
    // provisional visual placeholders until in-play comparison.
    constexpr float Seconds[] = {2.f,1.f,1.8f,1.23f,1.233f,1.23f,.5f};
    constexpr float ReleaseAt = 1.8f*59.f/67.f;
    const float OldTime = BombTime;
    BombTime += Dt;
    SinceShot += Dt;
    if (Bomb==EBomb::Throw && OldTime<ReleaseAt && BombTime>=ReleaseAt)
    {
        ReleaseBomb();
    }

    if (BombTime>=Seconds[int32(Bomb)])
    {
        if (Bomb==EBomb::Lower || Bomb==EBomb::Empty)
        {
            Bomb = EBomb::Off;
            Arms->SetSkeletalMeshAsset(ColtModel);
            PlayClip(Idle);
            return;
        }
        if (Bomb==EBomb::Throw)
        {
            if (!BombCount)
            {
                if (WantedWeapon==10) WantedWeapon = 2;
                PlayBomb(EBomb::Empty);
            }
            else PlayBomb(WantedWeapon==10 ? EBomb::Next : EBomb::Empty);
        }
        else if (Bomb==EBomb::Rest || Bomb==EBomb::Move)
            BombTime = FMath::Fmod(BombTime,Seconds[int32(Bomb)]);
        else
            PlayBomb(EBomb::Rest);
    }

    if (Bomb==EBomb::Rest || Bomb==EBomb::Move)
    {
        EBomb Next = GetVelocity().SizeSquared2D()>100 ? EBomb::Move : EBomb::Rest;
        if (!BombCount)
        {
            if (WantedWeapon==10) WantedWeapon = 2;
            Next = EBomb::Empty;
        }
        else if (WantedWeapon!=10) Next = EBomb::Lower;
        else if (Attack && ThrownBomb && !ThrownBomb->IsVisible()) Next = EBomb::Throw;
        if (Next!=Bomb) PlayBomb(Next);
    }
    const int32 Index = int32(Bomb);
    const float Length = BombClips[Index]->GetPlayLength();
    // Never round up into the hidden pose before the separate prop appears.
    const float Sample = 60.f*Length*BombTime/Seconds[Index];
    const float Time = (Bomb==EBomb::Throw ? FMath::FloorToFloat(Sample) : FMath::RoundToFloat(Sample))/60.f;
    Arms->SetPosition(FMath::Clamp(Time,0.f,Length),false);
}
