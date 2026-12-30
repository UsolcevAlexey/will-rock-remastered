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

void AWRRangePlayer::LoadShotgun()
{
    if (!FPackageName::DoesPackageExist(TEXT("/Game/Reference/Shotgun74/SK_FP"))) return;
    auto* Model = LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Reference/Shotgun74/SK_FP.SK_FP"));
    if (!Model) return;
    for (const TCHAR* Name : {TEXT("IDLE"),TEXT("RUN"),TEXT("SHOOT"),TEXT("RECHARGE"),
                              TEXT("TAKE_OFF"),TEXT("PUT_ON"),TEXT("IDLE_1")})
    {
        const FString Path = FString::Printf(TEXT("/Game/Reference/Shotgun74/SK_FPArmature_%s.SK_FPArmature_%s"),Name,Name);
        auto* Anim = LoadObject<UAnimSequence>(nullptr,*Path);
        if (!Anim || Anim->GetSkeleton()!=Model->GetSkeleton()) return;
        ShotgunClips.Add(Anim);
    }
    for (const TCHAR* Name : {TEXT("shoot_recharge"),TEXT("shoot_last"),TEXT("recharge"),
                              TEXT("rotate"),TEXT("drop_shell")})
    {
        FString Path = FString::Printf(TEXT("/Game/Reference/Shotgun74/wpn_shotgun_%s.wpn_shotgun_%s"),Name,Name);
        ShotgunSounds.Add(LoadObject<USoundBase>(nullptr,*Path));
    }
    ShotgunModel = Model;
}

void AWRRangePlayer::PlayShotgun(EShotgun Next)
{
    ShotgunTime = 0;
    Shotgun = Next;
    RestCycles = 0;
    Arms->SetAnimation(ShotgunClips[int32(Next)]);
    Arms->Stop();
    if (Next==EShotgun::Load) UGameplayStatics::PlaySound2D(this,ShotgunSounds[2]);
    if (Next==EShotgun::Inspect) UGameplayStatics::PlaySound2D(this,ShotgunSounds[3]);
}

void AWRRangePlayer::Blast()
{
    // Muzzle position in mesh space on the first frame of SHOOT.
    Flash->SetWorldLocation(Arms->GetComponentTransform().TransformPosition(FVector(89.90,-1.14,8.58)));
    --Shells;
    PlayShotgun(EShotgun::Blast);
    SinceShot = 0;
    bHit = false;
    UGameplayStatics::PlaySound2D(this,ShotgunSounds[Shells ? 0 : 1]);
    // Prototype pattern. The template describes animation, not ballistic tuning.
    const FVector Origin = Camera->GetComponentLocation();
    const FRotationMatrix Aim(Controller->GetControlRotation());
    int32 EnemyHits = 0;
    for (int32 I=0; I<8; ++I)
    {
        const float Angle = 2*PI*I/7;
        const double Radius = I==0 ? 0. : .045;
        FVector Ray = Aim.GetUnitAxis(EAxis::X)+Radius*(FMath::Cos(Angle)*Aim.GetUnitAxis(EAxis::Y)
            +FMath::Sin(Angle)*Aim.GetUnitAxis(EAxis::Z));
        FHitResult Hit;
        if (!GetWorld()->LineTraceSingleByChannel(Hit,Origin,Origin+Ray*20000,ECC_Visibility,
            FCollisionQueryParams(NAME_None,false,this))) continue;
        if (!bHit) Impact = Hit.ImpactPoint;
        bHit = true;
        if (Enemy && Hit.GetActor()==Enemy) ++EnemyHits;
        else if (Hit.GetActor() && Hit.GetActor()->ActorHasTag(TEXT("Bull"))) Hit.GetActor()->Destroy();
    }
    if (EnemyHits) Enemy->Bullet();
    if (EnemyHits>=4) Enemy->Bullet();
}

void AWRRangePlayer::TickShotgun(float Dt,bool Attack,bool Recharge)
{
    // Source milliseconds converted to seconds, in EShotgun order.
    constexpr float Duration[] = {1.3f,1.f,1.f,2.f,.5f,.5f,.9f};
    const float Old = ShotgunTime;
    ShotgunTime += Dt;
    SinceShot += Dt;
    if (Recharge && Shells<TubeSize && Shotgun!=EShotgun::Load) bPendingReload = true;
    if (Shotgun==EShotgun::Blast && Old<.58f && ShotgunTime>=.58f)
        UGameplayStatics::PlaySound2D(this,ShotgunSounds[4]);
    if (ShotgunTime>=Duration[int32(Shotgun)])
    {
        if (Shotgun==EShotgun::Lower)
        {
            Shotgun = EShotgun::Off;
            Arms->SetSkeletalMeshAsset(ColtModel);
            Flash->SetRelativeLocation(FVector(72,16.6,-6.5));
            bPendingReload = false;
            PlayClip(Idle);
            return;
        }
        if (Shotgun==EShotgun::Load) Shells = TubeSize;
        if (Shotgun==EShotgun::Rest)
        {
            if (++RestCycles==6) PlayShotgun(EShotgun::Inspect);
            else ShotgunTime -= Duration[int32(Shotgun)];
        }
        else if (Shotgun==EShotgun::Move) ShotgunTime = FMath::Fmod(ShotgunTime,1.f);
        else PlayShotgun(EShotgun::Rest);
    }
    if (Shotgun==EShotgun::Rest || Shotgun==EShotgun::Move || Shotgun==EShotgun::Inspect)
    {
        const bool Moving = GetVelocity().SizeSquared2D()>100;
        if (WantedWeapon!=3) PlayShotgun(EShotgun::Lower);
        else if (!Shells || bPendingReload) PlayShotgun(EShotgun::Load);
        else if (Attack) Blast();
        else if (Moving && Shotgun!=EShotgun::Move) PlayShotgun(EShotgun::Move);
        else if (!Moving && Shotgun==EShotgun::Move) PlayShotgun(EShotgun::Rest);
        bPendingReload = false;
    }
    Flash->SetIntensity(SinceShot<.06f ? 1800.f : 0.f);
    const int32 Index = int32(Shotgun);
    Arms->SetPosition(ShotgunClips[Index]->GetPlayLength()*ShotgunTime/Duration[Index],false);
}
