#include "WRRange.h"
#include "Misc/PackageName.h"
#include "WRCanyonAir.h"
#include "WRMinotaur.h"
#include "Engine/Texture2D.h"
#include "UObject/UObjectIterator.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "UnrealClient.h"

AWRRangeMode::AWRRangeMode()
{
    DefaultPawnClass = AWRRangePlayer::StaticClass();
    HUDClass = AWRRangeHUD::StaticClass();
}

AWRRangePlayer::AWRRangePlayer()
{
    PrimaryActorTick.bCanEverTick = true;
    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Eyes"));
    Camera->SetupAttachment(RootComponent);
    Camera->SetRelativeLocation(FVector(0,0,64));
    Camera->bUsePawnControlRotation = true;
    Arms = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Colt"));
    Arms->SetupAttachment(Camera);
    Arms->SetRelativeTransform(FTransform(FRotator(-1.377,3,0), FVector(-44.874,-22.201,19.832)).Inverse());
    Arms->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Arms->SetCastShadow(false);
    Flash = CreateDefaultSubobject<UPointLightComponent>(TEXT("Muzzle"));
    Flash->SetupAttachment(Camera);
    Flash->SetRelativeLocation(FVector(72,16.6,-6.5));
    Flash->SetLightColor(FLinearColor(1,.48f,.12f));
    Flash->SetAttenuationRadius(260);
    Flash->SetCastShadows(false);
    Flash->SetIntensity(0);
    GetCharacterMovement()->MaxWalkSpeed = 620;
    GetCharacterMovement()->MaxAcceleration = 7200;
    GetCharacterMovement()->BrakingDecelerationWalking = 7200;
    GetCharacterMovement()->JumpZVelocity = 440;
    GetCharacterMovement()->AirControl = .55f;
}

void AWRRangePlayer::BeginPlay()
{
    Super::BeginPlay();
    bReel = FParse::Param(FCommandLine::Get(),TEXT("WRGameplayReel"));
    const bool bArt = GetWorld()->GetMapName().EndsWith(TEXT("OutdoorArt"));
    bDetailTour = bArt && FParse::Param(FCommandLine::Get(),TEXT("WRDetailTour"));
    if (bArt || GetWorld()->GetMapName().EndsWith(TEXT("OutdoorStart")))
    {
        // Calibrated against a two-second forward run from start_pos.
        GetCharacterMovement()->MaxWalkSpeed = 1045;
        Camera->PostProcessSettings.bOverride_AutoExposureBias = true;
        Camera->PostProcessSettings.AutoExposureBias = -0.6f;
        if (bArt)
        {
            auto& Look = Camera->PostProcessSettings;
            Look.bOverride_DynamicGlobalIlluminationMethod = true;
            Look.DynamicGlobalIlluminationMethod = EDynamicGlobalIlluminationMethod::Lumen;
            Look.bOverride_ReflectionMethod = true;
            Look.ReflectionMethod = EReflectionMethod::Lumen;
            Look.bOverride_LumenFinalGatherQuality = true;
            Look.LumenFinalGatherQuality = 2.f;
            Look.bOverride_WhiteTemp = true;
            Look.WhiteTemp = 6900.f;
            Look.AutoExposureBias = -.25f;
        }
        bOutdoorReplay = FParse::Param(FCommandLine::Get(),TEXT("WROutdoorReplay"));
    }
    const TCHAR* Rig = FPackageName::DoesPackageExist(TEXT("/Game/Reference/FP87/SK_FP")) ? TEXT("FP87") : TEXT("FP53");
    const FString MeshPath = FString::Printf(TEXT("/Game/Reference/%s/SK_FP.SK_FP"),Rig);
    Arms->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr,*MeshPath));
    Arms->SetAnimationMode(EAnimationMode::AnimationSingleNode);
    Arms->AddTickPrerequisiteActor(this);
    for (const TCHAR* Name : {TEXT("IDLE"),TEXT("RUN"),TEXT("SHOOT"),TEXT("PREPARE_TO_SHOOT"),TEXT("RECHARGE"),TEXT("FORCE_RECHARGE")})
    {
        FString Path = FString::Printf(TEXT("/Game/Reference/%s/SK_FPArmature_%s.SK_FPArmature_%s"),Rig,Name,Name);
        UAnimSequence* Seq = LoadObject<UAnimSequence>(nullptr,*Path);
        if (!Seq || !Arms->GetSkeletalMeshAsset() || Arms->GetSkeletalMeshAsset()->GetSkeleton()!=Seq->GetSkeleton())
        {
            UE_LOG(LogTemp,Error,TEXT("WR range missing compatible rig %s"),Name);
            SetActorTickEnabled(false);
            return;
        }
        Clips.Add(Seq);
    }
    ColtModel = Arms->GetSkeletalMeshAsset();
    LoadShovel();
    LoadShotgun();
    LoadMachine();
    LoadCrossbow();
    LoadBomb();
    LoadMinigunPreview();
    LoadBazookaPreview();
    LoadAcidPreview();
    LoadMedusaPreview();
    LoadAtomicPreview();
    Shot = LoadObject<USoundBase>(nullptr,TEXT("/Game/Range55/wpn_colt_shoot.wpn_colt_shoot"));
    Reload = LoadObject<USoundBase>(nullptr,TEXT("/Game/Range55/wpn_colt_recharge.wpn_colt_recharge"));
    PlayClip(Idle);
    if (GetWorld()->GetPackage()->GetName().Contains(TEXT("/Material63/")) && FParse::Param(FCommandLine::Get(),TEXT("WRAir")))
    {
        Air = NewObject<UWRCanyonAir>(this);
        Air->RegisterComponent();
        Air->Initialize();
    }
    if (bArt && FParse::Param(FCommandLine::Get(),TEXT("WRMino")))
    {
        bFight = FParse::Param(FCommandLine::Get(),TEXT("WRFight"));
        SetActorLocation(FVector(16700,720,1110));
        Enemy = GetWorld()->SpawnActor<AWRMinotaur>(FVector(17450,720,1080),FRotator(0,180,0));
        if (Enemy) Enemy->Setup(this);
    }
    if (auto* PC = Cast<APlayerController>(Controller)) PC->SetInputMode(FInputModeGameOnly());
}

void AWRRangePlayer::PlayClip(EClip Next)
{
    Clip = Next;
    Phase = 0;
    Arms->SetAnimation(Clips[Clip]);
    Arms->Stop();
    if (Next >= EmptyReload)
    {
        UGameplayStatics::PlaySound2D(this,Reload);
        UE_LOG(LogTemp,Display,TEXT("WR range reload frame=%d ammo=%d"),Frame,Ammo);
    }
}

void AWRRangePlayer::Shoot()
{
    --Ammo;
    PlayClip(Fire);
    SinceShot = 0;
    UGameplayStatics::PlaySound2D(this,Shot);
    FHitResult Hit;
    const FVector Origin = Camera->GetComponentLocation();
    const FVector End = Origin + Controller->GetControlRotation().Vector()*20000;
    bHit = GetWorld()->LineTraceSingleByChannel(Hit,Origin,End,ECC_Visibility,FCollisionQueryParams(NAME_None,false,this));
    if (bHit) Impact = Hit.ImpactPoint;
    AActor* Target = Hit.GetActor();
    const bool bBull = Target && Target->ActorHasTag(TEXT("Bull"));
    if (Enemy && Target==Enemy) Enemy->Bullet();
    if (bBull) Target->Destroy();
    UE_LOG(LogTemp,Display,TEXT("WR range shot frame=%d ammo=%d bull=%d"),Frame,Ammo,int32(bBull));
}

void AWRRangePlayer::Tick(float Dt)
{
    Super::Tick(Dt);
    auto* PC = Cast<APlayerController>(Controller);
    if (!PC || Clip < 0) return;
    float X,Y;
    PC->GetInputMouseDelta(X,Y);
    FRotator Aim = PC->GetControlRotation().GetNormalized();
    Aim.Yaw += X*.14f;
    Aim.Pitch = FMath::Clamp(Aim.Pitch-Y*.14,-85.,85.);
    float Forward = int(PC->IsInputKeyDown(EKeys::W))-int(PC->IsInputKeyDown(EKeys::S));
    float Right = int(PC->IsInputKeyDown(EKeys::D))-int(PC->IsInputKeyDown(EKeys::A));
    bool bJump = PC->WasInputKeyJustPressed(EKeys::SpaceBar);
    bool bShoot = PC->IsInputKeyDown(EKeys::LeftMouseButton) || PC->WasInputKeyJustPressed(EKeys::LeftMouseButton);
    bool bReload = PC->WasInputKeyJustPressed(EKeys::R);
    const bool bRestored = GetWorld()->GetPackage()->GetName().Contains(TEXT("/Material63/"));
    const bool bSculpt = GetWorld()->GetPackage()->GetName().Contains(TEXT("/Sculpt61/"));
    if (bDetailTour)
    {
        // Equal camera tracks for both maps, including a short settling interval per cut.
        struct FShot { FVector From, To, Focus; float Fov; };
        static const FShot Views[] = {
            {{1040,-310,102},{1330,-440,70},{2070,-1120,-130},58},
            {{2240,-164,70},{2300,80,80},{2880,38,2},65},
            {{7700,180,2060},{8050,570,2200},{11000,880,3190},60},
            {{9770,2190,1870},{9860,2640,1940},{11010,2700,1930},42}
        };
        const int32 Index = FMath::Clamp(Frame/72,0,3);
        const int32 Local = Frame-Index*72-12;
        const FShot& View = Views[Index];
        const FVector Pos = FMath::Lerp(View.From,View.To,FMath::Clamp(Local/59.,0.,1.));
        Arms->SetVisibility(false);
        Camera->bUsePawnControlRotation = false;
        Camera->SetAbsolute(true,true,false);
        Camera->SetWorldLocationAndRotation(Pos,(View.Focus-Pos).Rotation());
        Camera->SetFieldOfView(View.Fov);
        if (Air) Air->Advance(Dt,Frame,Pos,false);
        if (Local>=0 && Local<60)
            FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Tour%d_%04d.png"),Air ? 67 : bRestored ? 63 : bSculpt ? 61 : 59,Index*60+Local),false,false);
        ++Frame;
        return;
    }
    if (Air) Air->Advance(Dt,Frame,Camera->GetComponentLocation(),GetCharacterMovement()->IsMovingOnGround());
    if (Enemy && Health>0)
    {
        Health = FMath::Max(0,Health-Enemy->Advance(Dt,Frame));
        if (!Health) PC->SetIgnoreMoveInput(true);
    }
    if (Enemy && bFight)
    {
        Aim = FMath::RInterpTo(Aim,(Enemy->GetActorLocation()-Camera->GetComponentLocation()).Rotation(),Dt,8);
        Forward = Right = 0;
        bShoot = Frame==165 || Frame==190 || Frame==210 || Frame==230;
        bJump = bReload = false;
    }
    else if (bOutdoorReplay)
    {
        Forward = Frame>=45 && Frame<105 ? 1 : 0;
        Aim = FRotator::ZeroRotator;
        Right = 0;
        bJump = bShoot = bReload = false;
        if (Frame>=0 && Frame<240)
        {
            const bool bArt = GetWorld()->GetMapName().EndsWith(TEXT("OutdoorArt"));
            if (bArt && Frame==60) PC->ConsoleCommand(TEXT("r.LumenScene.DumpStats 1"));
            const TCHAR* Prefix = Air ? TEXT("Air") : bRestored ? TEXT("Restored") : bSculpt ? TEXT("Sculpt") : bArt ? TEXT("Art") : TEXT("Outdoor");
            if (bRestored && FParse::Param(FCommandLine::Get(),TEXT("WRTextureCheck")))
            {
                if (Frame==0 || Frame==42 || Frame==82 || Frame==120 || Frame==155 || Frame==239)
                {
                    int64 WorldBytes = 0, ArtBytes = 0;
                    int32 Maps = 0;
                    for (TObjectIterator<UTexture2D> It; It; ++It)
                    {
                        const FString Path = It->GetPathName();
                        if (!Path.StartsWith(TEXT("/Game/"))) continue;
                        const int64 Size = It->CalcTextureMemorySizeEnum(TMC_ResidentMips);
                        WorldBytes += Size;
                        if (Path.StartsWith(TEXT("/Game/Material63/")))
                        {
                            ArtBytes += Size;
                            ++Maps;
                        }
                    }
                    UE_LOG(LogTemp,Display,TEXT("WR texture frame=%d game=%lld restored=%lld maps=%d"),Frame,WorldBytes,ArtBytes,Maps);
                    const TCHAR* Mode = FParse::Param(FCommandLine::Get(),TEXT("WRReference")) ? TEXT("Full") : TEXT("Stream");
                    FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Texture%s%04d.png"),Mode,Frame),false,false);
                }
            }
            else
            {
                FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("%s%04d.png"),Prefix,Frame),false,false);
            }
            if (Frame%30==0 || Frame==239)
                UE_LOG(LogTemp,Display,TEXT("WR outdoor frame=%d %s grounded=%d"),Frame,*GetActorLocation().ToString(),int32(GetCharacterMovement()->IsMovingOnGround()));
        }
    }
    else if (bReel)
    {
        // Replay substitutes inputs only. Physics, weapon state and traces stay live.
        Forward = Frame>=12 && Frame<42 ? 1 : Frame>=185 && Frame<209 ? -1 : 0;
        Right = Frame>=60 && Frame<81 ? -1 : Frame>=112 && Frame<150 ? 1 : 0;
        bJump = Frame==121;
        const double Lane = Frame<63 ? 0 : Frame<140 ? -550 : Frame<230 ? 550 : 0;
        Aim = FMath::RInterpTo(Aim,(FVector(1400,Lane,155)-Camera->GetComponentLocation()).Rotation(),Dt,6);
        bShoot = Frame==51 || Frame==94 || (Frame>=170 && Frame<294) || Frame==377;
        bReload = Frame==101;
        if (Frame>=0 && Frame<390)
            FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Range%04d.png"),Frame),false,false);
    }
    if (!Health) bShoot = bReload = bJump = false;
    PC->SetControlRotation(Aim);
    const FRotator Flat(0,Aim.Yaw,0);
    AddMovementInput(Flat.Vector(),Forward);
    AddMovementInput(FRotationMatrix(Flat).GetUnitAxis(EAxis::Y),Right);
    if (bJump) Jump(); else StopJumping();

    TickThrownBomb(Dt);
    if (ShovelModel && PC->WasInputKeyJustPressed(EKeys::One)) WantedWeapon = 1;
    if (PC->WasInputKeyJustPressed(EKeys::Two)) WantedWeapon = 2;
    if (ShotgunModel && PC->WasInputKeyJustPressed(EKeys::Three)) WantedWeapon = 3;
    if (MachineModel && PC->WasInputKeyJustPressed(EKeys::Four)) WantedWeapon = 4;
    if (CrossbowModel && PC->WasInputKeyJustPressed(EKeys::Five)) WantedWeapon = 5;
    if (BombModel && BombCount && PC->WasInputKeyJustPressed(EKeys::Zero)) WantedWeapon = 10;
    if (BazookaPreviewModel && PC->WasInputKeyJustPressed(EKeys::Six)) WantedWeapon = 6;
    if (AcidPreviewModel && PC->WasInputKeyJustPressed(EKeys::Seven)) WantedWeapon = 7;
    if (MedusaPreviewModel && PC->WasInputKeyJustPressed(EKeys::Eight)) WantedWeapon = 8;
    if (AtomicPreviewModel && PC->WasInputKeyJustPressed(EKeys::Hyphen)) WantedWeapon = 11;
    if (MinigunPreviewModel && PC->WasInputKeyJustPressed(EKeys::Nine)) WantedWeapon = 9;
    const bool CanEquip = Shovel==EShovel::Off && Shotgun==EShotgun::Off && Machine==EMachine::Off &&
        Bow==EBow::Off && Bomb==EBomb::Off && MngPreview==EMinigunPreview::Off &&
        BskPreview==EBazookaPreview::Off && AcidPreview==EAcidPreview::Off &&
        MedusaPreview==EMedusaPreview::Off && AtomicPreview==EAtomicPreview::Off && Clip<=Run;
    if (CanEquip && WantedWeapon==7)
    {
        Arms->SetSkeletalMeshAsset(AcidPreviewModel);
        PlayAcidPreview(EAcidPreview::Raise);
        Flash->SetIntensity(0);
        bPendingReload = bHit = false;
        SinceShot = 10;
    }
    if (AcidPreview!=EAcidPreview::Off)
    {
        TickAcidPreview(Dt,bShoot,bReload,PC->IsInputKeyDown(EKeys::LeftShift));
        ++Frame;
        return;
    }
    if (CanEquip && WantedWeapon==8)
    {
        Arms->SetSkeletalMeshAsset(MedusaPreviewModel);
        PlayMedusaPreview(EMedusaPreview::Raise);
        Flash->SetIntensity(0);
        bPendingReload = bHit = false;
        SinceShot = 10;
    }
    if (MedusaPreview!=EMedusaPreview::Off)
    {
        TickMedusaPreview(Dt,bShoot,bReload);
        ++Frame;
        return;
    }
    if (CanEquip && WantedWeapon==11)
    {
        Arms->SetSkeletalMeshAsset(AtomicPreviewModel);
        PlayAtomicPreview(EAtomicPreview::Raise);
        Flash->SetIntensity(0);
        bPendingReload = bHit = false;
        SinceShot = 10;
    }
    if (AtomicPreview!=EAtomicPreview::Off)
    {
        TickAtomicPreview(Dt,bShoot,bReload,PC->IsInputKeyDown(EKeys::LeftShift));
        ++Frame;
        return;
    }
    if (CanEquip && WantedWeapon==6)
    {
        Arms->SetSkeletalMeshAsset(BazookaPreviewModel);
        PlayBazookaPreview(EBazookaPreview::Raise);
        Flash->SetIntensity(0);
        bPendingReload = bHit = false;
        SinceShot = 10;
    }
    if (BskPreview!=EBazookaPreview::Off)
    {
        TickBazookaPreview(Dt,bShoot);
        ++Frame;
        return;
    }
    if (CanEquip && WantedWeapon==9)
    {
        Arms->SetSkeletalMeshAsset(MinigunPreviewModel);
        PlayMinigunPreview(EMinigunPreview::Raise);
        Flash->SetIntensity(0);
        bPendingReload = bHit = false;
        SinceShot = 10;
    }
    if (MngPreview!=EMinigunPreview::Off)
    {
        TickMinigunPreview(Dt,bShoot,bReload);
        ++Frame;
        return;
    }
    if (CanEquip && WantedWeapon==10)
    {
        Arms->SetSkeletalMeshAsset(BombModel);
        PlayBomb(EBomb::Raise);
        Flash->SetIntensity(0);
        bPendingReload = bHit = false;
        SinceShot = 10;
    }
    if (Bomb!=EBomb::Off)
    {
        TickBomb(Dt,bShoot);
        ++Frame;
        return;
    }
    if (CanEquip && WantedWeapon==5)
    {
        Arms->SetSkeletalMeshAsset(CrossbowModel);
        BaseFov = Camera->FieldOfView;
        PlayBow(EBow::Raise);
        Flash->SetIntensity(0);
        bPendingReload = bHit = false;
        SinceShot = 10;
    }
    if (Bow!=EBow::Off)
    {
        TickBow(Dt,bShoot,bReload,Health>0 && PC->IsInputKeyDown(EKeys::RightMouseButton));
        ++Frame;
        return;
    }
    if (CanEquip && WantedWeapon==4)
    {
        Arms->SetSkeletalMeshAsset(MachineModel);
        PlayMachine(EMachine::Raise);
        bPendingReload = bHit = false;
        SinceShot = 10;
    }
    if (Machine!=EMachine::Off)
    {
        TickMachine(Dt,bShoot);
        ++Frame;
        return;
    }
    if (CanEquip && WantedWeapon==3)
    {
        Arms->SetSkeletalMeshAsset(ShotgunModel);
        PlayShotgun(EShotgun::Raise);
        bPendingReload = bHit = false;
        SinceShot = 10;
    }
    if (Shotgun!=EShotgun::Off)
    {
        TickShotgun(Dt,bShoot,bReload);
        ++Frame;
        return;
    }
    if (CanEquip && WantedWeapon==1)
    {
        Arms->SetSkeletalMeshAsset(ShovelModel);
        PlayShovel(EShovel::Raise);
        Flash->SetIntensity(0);
        bPendingReload = bHit = false;
    }
    if (Shovel!=EShovel::Off)
    {
        SinceShot += Dt;
        TickShovel(Dt,bShoot,WantedWeapon!=1);
        ++Frame;
        return;
    }
    if (bReload && Clip<EmptyReload && Ammo<Capacity) bPendingReload = true;
    SinceShot += Dt;
    Phase += Dt;
    constexpr float Seconds[] = {1,1,.15f,.13f,2.23f,2.23f};
    if (Clip==Fire && Phase>=Seconds[Fire])
    {
        const float Carry = Phase-Seconds[Fire];
        PlayClip(Recover);
        Phase = Carry;
    }
    if (Clip>=Recover && Phase>=Seconds[Clip])
    {
        if (Clip>=EmptyReload)
        {
            Ammo = Capacity;
            UE_LOG(LogTemp,Display,TEXT("WR range ready frame=%d ammo=%d"),Frame,Ammo);
        }
        PlayClip(Idle);
    }
    if (Clip<=Run)
    {
        const EClip Move = GetVelocity().SizeSquared2D()>100 ? Run : Idle;
        if (!Ammo) PlayClip(EmptyReload);
        else if (bPendingReload) PlayClip(TacticalReload);
        else if (bShoot) Shoot();
        else if (Clip!=Move) PlayClip(Move);
        else Phase = FMath::Fmod(Phase,1.f);
        bPendingReload = false;
    }
    Flash->SetIntensity(SinceShot<.06f ? 1250.f : 0.f);
    const float Time = Clips[Clip]->GetPlayLength()*Phase/Seconds[Clip];
    Arms->SetPosition(FMath::RoundToInt(Time*60)/60.f,false);
    ++Frame;
}

void AWRRangeHUD::DrawHUD()
{
    Super::DrawHUD();
    const auto* P = Cast<AWRRangePlayer>(GetOwningPawn());
    if (!P || !Canvas || P->bDetailTour) return;
    const float X = Canvas->SizeX*.5f, Y = Canvas->SizeY*.5f, S = Y/540;
    const FLinearColor Gold(1,.68f,.18f);
    if (P->Enemy)
        DrawText(P->Health ? FString::Printf(TEXT("HP  %d"),P->Health) : FString(TEXT("DEFEATED")),Gold,44*S,2*Y-90*S,nullptr,3*S);
    const float Age = P->SinceShot;
    for (int I=0; I<4; ++I)
    {
        float A = I*HALF_PI;
        float DX = FMath::Cos(A)*S, DY = FMath::Sin(A)*S;
        DrawLine(X+DX*6,Y+DY*6,X+DX*17,Y+DY*17,FLinearColor::White,2*S);
    }
    auto Burst = [&](FVector Pos,float Radius,int Rays)
    {
        const FVector C = Project(Pos);
        if (C.Z<=0) return;
        for (int I=0; I<Rays; ++I)
        {
            const float A = I*2.4f;
            float R = Radius*S*(.3f+.7f*FMath::Square(FMath::Cos(I*1.7f)));
            for (int Layer=5; Layer>0; --Layer)
            {
                const float T = Layer*.2f;
                const FLinearColor Flame(1,1-.6f*T,1-.97f*T,.65f-.58f*T);
                DrawLine(C.X,C.Y,C.X+R*T*FMath::Cos(A),C.Y+R*T*FMath::Sin(A),Flame,Radius*S*.11f*(1.1f-T));
            }
        }
    };
    if (P->BurstAge<.32f) Burst(P->BurstPosition,125*(1-P->BurstAge/.32f),45);
    if (P->Shovel!=AWRRangePlayer::EShovel::Off) return;
    if (P->MngPreview!=AWRRangePlayer::EMinigunPreview::Off ||
        P->BskPreview!=AWRRangePlayer::EBazookaPreview::Off ||
        P->AcidPreview!=AWRRangePlayer::EAcidPreview::Off ||
        P->MedusaPreview!=AWRRangePlayer::EMedusaPreview::Off ||
        P->AtomicPreview!=AWRRangePlayer::EAtomicPreview::Off)
    {
        DrawText(TEXT("VISUAL PREVIEW"),Gold,2*X-300*S,41*S,nullptr,2*S);
        return;
    }
    const bool HasBow = P->Bow!=AWRRangePlayer::EBow::Off;
    if (!HasBow && Age<.06f) Burst(P->Flash->GetComponentLocation(),90*(1-Age*10),39);
    if (P->bHit && Age<.14f) Burst(P->Impact,32*(1-Age*6),12);
    DrawRect(FLinearColor(0,0,0,.64f),2*X-212*S,35*S,178*S,60*S);
    const bool HasShotgun = P->Shotgun!=AWRRangePlayer::EShotgun::Off;
    int32 Rounds = P->Ammo;
    if (P->Bomb!=AWRRangePlayer::EBomb::Off) Rounds = P->BombCount;
    else if (HasBow) Rounds = P->Bolts;
    else if (P->Machine!=AWRRangePlayer::EMachine::Off) Rounds = P->MachineRounds;
    else if (HasShotgun) Rounds = P->Shells;
    DrawText(FString::Printf(TEXT("- / %02d"),Rounds),Gold,2*X-190*S,41*S,nullptr,3*S);
    if (P->Shotgun==AWRRangePlayer::EShotgun::Load)
        DrawRect(Gold,2*X-212*S,95*S,178*S*P->ShotgunTime/2.f,4*S);
    if (P->Clip>=AWRRangePlayer::EmptyReload)
        DrawRect(Gold,2*X-212*S,95*S,178*S*P->Phase/2.23f,4*S);
}
