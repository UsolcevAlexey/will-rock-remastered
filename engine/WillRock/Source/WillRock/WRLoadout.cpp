#include "WRRange.h"
#include "WRWeaponFX.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Sound/SoundBase.h"

namespace
{
template<class T>
T* WRAsset(const FString& Base,const FString& Name)
{
    const FString Path=Base+Name;
    return FPackageName::DoesPackageExist(Path) ? LoadObject<T>(nullptr,*(Path+TEXT(".")+Name)) : nullptr;
}

FString SoundName(WR::Weapon W,const TCHAR* Cue)
{
    return FString::Printf(TEXT("wpn_%s_%s"),ANSI_TO_TCHAR(WR::Table[W].Audio),Cue);
}
}

void AWRRangePlayer::LoadArsenal()
{
    Kit.Legacy=FParse::Param(FCommandLine::Get(),TEXT("WRNuke83"));
    Models.SetNum(WR::Count);
    Animations.SetNum(int(WR::Count)*int(WR::Actions));
    const TCHAR* Cues[]={
        TEXT(""),TEXT("swipe hit_body hit_wall"),TEXT("shoot recharge drop_shell"),
        TEXT("shoot_recharge shoot_last recharge rotate drop_shell"),
        TEXT("shoot shell hit_body hit hit_water"),
        TEXT("shoot shoot_last reload recharge force_recharge zoom appear hit_ground"),
        TEXT("shoot fly hit hit_water shoot_water"),TEXT("shoot recharge force_recharge hit_ground"),
        TEXT("gun_shoot gun_recharge opp_break"),
        TEXT("start_shoot shoot stop_shoot recharge force_recharge shell"),
        TEXT("shoot fall explode"),TEXT("shoot recharge_1 recharge_2 force_recharge explode")
    };
    for (const auto W:WR::Order)
    {
        const auto& Spec=WR::Table[W];
        FString Folder=ANSI_TO_TCHAR(Spec.Folder);
        if (W==WR::Medusa && Kit.Legacy) Folder=TEXT("Nuke83");
        if (W==WR::Colt && !FPackageName::DoesPackageExist(TEXT("/Game/Reference/FP87/SK_FP"))) Folder=TEXT("FP53");
        const FString Base=TEXT("/Game/Reference/")+Folder+TEXT("/");
        auto* Model=WRAsset<USkeletalMesh>(Base,TEXT("SK_FP"));
        if (!Model) continue;
        Models[W]=Model;
        bool Complete=true;
        for (int32 I=0; I<WR::Actions; ++I)
        {
            if (!Spec.Milliseconds[I]) continue;
            const FString Name=FString(TEXT("SK_FPArmature_"))+ANSI_TO_TCHAR(WR::Clips[I]);
            auto* Anim=WRAsset<UAnimSequence>(Base,Name);
            if (!Anim || Anim->GetSkeleton()!=Model->GetSkeleton() || Anim->GetPlayLength()<=0)
            {
                UE_LOG(LogTemp,Warning,TEXT("WR invalid sequence %s%s"),*Base,*Name);
                Complete=false;
            }
            Animations[int(W)*WR::Actions+I]=Anim;
        }
        TArray<FString> Names;
        FString(Cues[W]).ParseIntoArrayWS(Names);
        for (const FString& S:Names)
        {
            FString Key=SoundName(W,*S);
            FString Path=W==WR::Colt ? FString(TEXT("/Game/Range55/")) : Base;
            if (Kit.Legacy && W==WR::Medusa && S==TEXT("opp_break")) Path=TEXT("/Game/Reference/Medusa81/");
            if (auto* Sound=WRAsset<USoundBase>(Path,Key)) Audio.Add(Key,Sound);
            else UE_LOG(LogTemp,Warning,TEXT("WR missing cue %s"),*Key);
        }
        if (W==WR::Mine || W==WR::Atomic || W==WR::Fireball)
        {
            auto* Prop=WRAsset<UStaticMesh>(Base,W==WR::Mine ? TEXT("SM_Thrown") : TEXT("SM_Projectile"));
            if (Prop) Props.Add(W,Prop);
            else Complete=false;
        }
        Kit.Available[W]=Complete;
    }
}

USoundBase* AWRRangePlayer::Recording(WR::Weapon W,const TCHAR* Name) const
{
    return Audio.FindRef(SoundName(W,Name)).Get();
}

void AWRRangePlayer::Cue(WR::Weapon W,const TCHAR* Name,const FVector* At)
{
    if (USoundBase* S=Recording(W,Name))
    {
        if (At) UGameplayStatics::PlaySoundAtLocation(this,S,*At);
        else UGameplayStatics::PlaySound2D(this,S);
    }
}

void AWRRangePlayer::StopMotor()
{
    if (IsValid(Motor)) Motor->FadeOut(.025f,0);
    Motor=nullptr;
}

void AWRRangePlayer::EndPlay(const EEndPlayReason::Type Reason)
{
    StopMotor();
    for (auto& F:Flights) if (F.Loop.IsValid()) F.Loop->Stop();
    Super::EndPlay(Reason);
}

void AWRRangePlayer::EquipPose()
{
    const auto W=Kit.Active;
    const auto A=Kit.State;
    if (Arms->GetSkeletalMeshAsset()!=Models[W].Get())
    {
        Arms->SetSkeletalMeshAsset(Models[W]);
        // The minigun's baked muzzle is just 5 cm from the eye. Scale about
        // the eye to clear the near clip plane without changing its projection.
        FTransform Rig=FTransform(FRotator(-1.377,3,0),FVector(-44.874,-22.201,19.832)).Inverse();
        if (W==WR::Mini)
        {
            Rig.SetScale3D(FVector(22));
            Rig.SetTranslation(Rig.GetTranslation()*22);
        }
        Arms->SetRelativeTransform(Rig);
    }
    Arms->SetAnimation(Animations[int(W)*WR::Actions+A]);
    Arms->Stop();
    Arms->SetPosition(0,false);
    if (W!=WR::Mini || A!=WR::Shoot) StopMotor();
    if (Kit.Reloading() || A==WR::Down || A==WR::EmptyDown) FX->CoolBarrel();
    if (Kit.Reloading())
    {
        if (W==WR::Mine) return;
        if (W==WR::Colt) UE_LOG(LogTemp,Display,TEXT("WR range reload frame=%d ammo=%d"),Frame,Kit.Loaded[W]);
        const bool Force=A==WR::Tactical && W!=WR::Colt;
        Cue(W,Force ? TEXT("force_recharge") : W==WR::Atomic ? TEXT("recharge_1") :
            W==WR::Medusa ? TEXT("gun_recharge") : TEXT("recharge"));
    }
    if (W==WR::Shovel && A==WR::Shoot) Cue(W,TEXT("swipe"));
    if (W==WR::Bow && A==WR::Prepare) Cue(W,TEXT("reload"));
    if (W==WR::Bow && A==WR::Up) Cue(W,TEXT("appear"));
    if (W==WR::Shotgun && A==WR::Alternate) Cue(W,TEXT("rotate"));
    if (A==WR::SpinUp) Cue(W,TEXT("start_shoot"));
    if (A==WR::SpinDown) Cue(W,TEXT("stop_shoot"));
}

void AWRRangePlayer::AdvanceWeapons(float Dt,WR::Input Input,bool AimHeld)
{
    AdvanceFlights(Dt);
    if (Health)
    {
        Kit.Advance(Dt,Input,[this](WR::Event E)
        {
            switch (E)
            {
            case WR::Pose: EquipPose(); break;
            case WR::Discharge: FireWeapon(); break;
            case WR::Seat: Cue(Kit.Active,TEXT("recharge_2")); break;
            case WR::Refilled:
                if (Kit.Active==WR::Colt) UE_LOG(LogTemp,Display,TEXT("WR range ready frame=%d ammo=%d"),Frame,Kit.Loaded[WR::Colt]);
                break;
            case WR::Casing:
                FX->Eject(Kit.Active,Camera->GetComponentTransform().TransformPosition(
                    Kit.Active==WR::Colt ? FVector(52,15,-11) : FVector(68,18,-16)),Camera->GetComponentRotation());
                Cue(Kit.Active,Kit.Active==WR::Mini || Kit.Active==WR::Lewis ? TEXT("shell") : TEXT("drop_shell"));
                break;
            }
        });
        auto* Seq=Animations[int(Kit.Active)*WR::Actions+Kit.State].Get();
        const float FrameTime=60.f*Seq->GetPlayLength()*Kit.Time/Kit.Duration();
        const float Sample=Kit.Active==WR::Mine && Kit.State==WR::Shoot ?
            FMath::FloorToFloat(FrameTime) : FMath::RoundToFloat(FrameTime);
        Arms->SetPosition(FMath::Min(Seq->GetPlayLength(),Sample/60.f),false);
    }
    else { StopMotor(); FX->CoolBarrel(); }
    const bool Zoom=Health && AimHeld && Kit.Active==WR::Bow && Kit.Wanted==WR::Bow &&
        (Kit.Free() || Kit.State==WR::Shoot);
    if (Zoom!=bZoom)
    {
        bZoom=Zoom;
        Camera->SetFieldOfView(Zoom ? BaseFov*.5f : BaseFov);
        if (Zoom) Cue(WR::Bow,TEXT("zoom"));
    }
    FX->Advance(Dt);
}
