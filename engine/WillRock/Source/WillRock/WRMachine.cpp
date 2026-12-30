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

void AWRRangePlayer::LoadMachine()
{
    if (!FPackageName::DoesPackageExist(TEXT("/Game/Reference/Machine75/SK_FP"))) return;
    auto* Model = LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Reference/Machine75/SK_FP.SK_FP"));
    if (!Model) return;
    for (const TCHAR* Name : {TEXT("IDLE"),TEXT("RUN"),TEXT("SHOOT"),
                              TEXT("TAKE_OFF"),TEXT("PUT_ON")})
    {
        const FString Path = FString::Printf(TEXT("/Game/Reference/Machine75/SK_FPArmature_%s.SK_FPArmature_%s"),Name,Name);
        auto* Anim = LoadObject<UAnimSequence>(nullptr,*Path);
        if (!Anim || Anim->GetSkeleton()!=Model->GetSkeleton()) return;
        MachineClips.Add(Anim);
    }
    for (const TCHAR* Name : {TEXT("shoot"),TEXT("shell"),TEXT("hit_body"),TEXT("hit"),TEXT("hit_water")})
    {
        FString Path = FString::Printf(TEXT("/Game/Reference/Machine75/wpn_machinegun_%s.wpn_machinegun_%s"),Name,Name);
        MachineSounds.Add(LoadObject<USoundBase>(nullptr,*Path));
    }
    MachineModel = Model;
}

void AWRRangePlayer::PlayMachine(EMachine Next)
{
    MachineTime = 0;
    Machine = Next;
    Arms->SetAnimation(MachineClips[int32(Next)]);
    Arms->Stop();
    if (Next!=EMachine::Shot) return;

    --MachineRounds;
    SinceShot = 0;
    Flash->SetWorldLocation(Arms->GetComponentTransform().TransformPosition(FVector(112.64,3.805,-2.714)));
    UGameplayStatics::PlaySound2D(this,MachineSounds[0]);
    const FVector Origin = Camera->GetComponentLocation();
    const FVector End = Origin + Controller->GetControlRotation().Vector()*20000;
    FHitResult Hit;
    bHit = GetWorld()->LineTraceSingleByChannel(Hit,Origin,End,ECC_Visibility,
        FCollisionQueryParams(NAME_None,false,this));
    if (!bHit) return;
    Impact = Hit.ImpactPoint;
    AActor* Target = Hit.GetActor();
    const bool Body = Enemy && Target==Enemy;
    const int32 Sound = Body ? 2 : Target && Target->ActorHasTag(TEXT("Water")) ? 4 : 3;
    UGameplayStatics::PlaySoundAtLocation(this,MachineSounds[Sound],Impact);
    if (Body) Enemy->Bullet();
    else if (Target && Target->ActorHasTag(TEXT("Bull"))) Target->Destroy();
}

void AWRRangePlayer::TickMachine(float Dt,bool Attack)
{
    // Source timing in EMachine order. The draw is the reversed lowering action.
    constexpr float Duration[] = {2.f,1.f,.1f,.91f,.91f};
    SinceShot += Dt;
    const float Span = Duration[int32(Machine)];
    const float Old = MachineTime;
    MachineTime += Dt;
    if (Machine==EMachine::Shot && Old<.05f && MachineTime>=.05f)
        UGameplayStatics::PlaySound2D(this,MachineSounds[1]);
    if (Machine==EMachine::Lower && MachineTime>=Span)
    {
        Machine = EMachine::Off;
        Flash->SetRelativeLocation(FVector(72,16.6,-6.5));
        Arms->SetSkeletalMeshAsset(ColtModel);
        PlayClip(Idle);
        return;
    }
    if (Machine==EMachine::Rest || Machine==EMachine::Move || MachineTime>=Span)
    {
        if (WantedWeapon!=4) PlayMachine(EMachine::Lower);
        else if (Attack && MachineRounds>0)
        {
            // Preserve sub-frame timing in a burst without backfilling shots after a hitch.
            const float Carry = Machine==EMachine::Shot ? FMath::Fmod(MachineTime,Span) : 0.f;
            PlayMachine(EMachine::Shot);
            MachineTime = SinceShot = Carry;
            if (Carry>=.05f) UGameplayStatics::PlaySound2D(this,MachineSounds[1]);
        }
        else
        {
            const EMachine Locomotion = GetVelocity().SizeSquared2D()>100 ? EMachine::Move : EMachine::Rest;
            if (Machine!=Locomotion) PlayMachine(Locomotion);
            else MachineTime = FMath::Fmod(MachineTime,Span);
        }
    }
    Flash->SetIntensity(SinceShot<.05f ? 1350.f : 0.f);
    const int32 Index = int32(Machine);
    Arms->SetPosition(MachineClips[Index]->GetPlayLength()*MachineTime/Duration[Index],false);
}
