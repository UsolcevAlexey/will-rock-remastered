#include "WRMinotaur.h"
#include "WRArsenal.h"
#include "WRWeaponFX.h"
#include "ProceduralMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Serialization/MemoryReader.h"
#include "Sound/SoundBase.h"

AWRMinotaur::AWRMinotaur()
{
    auto* Body = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Body"));
    SetRootComponent(Body);
    Body->InitCapsuleSize(42,85);
    Body->SetCollisionProfileName(TEXT("BlockAllDynamic"));
    Mesh = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Skin"));
    Mesh->SetupAttachment(Body);
    Mesh->SetRelativeLocation(FVector(0,0,-100));
    Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Flame = CreateDefaultSubobject<UPointLightComponent>(TEXT("Axe"));
    Flame->SetupAttachment(Body);
    Flame->SetLightColor(FLinearColor(1,.24f,.03f));
    Flame->SetAttenuationRadius(300);
    Flame->SetIntensity(0);
    Flame->SetCastShadows(false);
}

void AWRMinotaur::Materials(bool Stone)
{
    const TCHAR* Names[] = {TEXT("minotavr3"),TEXT("minotavr1"),TEXT("minotavr2"),TEXT("Sekira")};
    for (int I=0; I<16; ++I)
    {
        if (!Faces[I].Source.Num()) continue;
        FString N = FString::Printf(TEXT("M_%s%s"),Names[I%4],Stone ? TEXT("Ston") : TEXT(""));
        Mesh->SetMaterial(I,LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Mino69/%s.%s"),*N,*N)));
        if (I/4==1) Mesh->SetMaterial(I+12,Mesh->GetMaterial(I));
    }
}

void AWRMinotaur::Setup(AActor* Player,bool Practice)
{
    Victim = Player;
    SetActorEnableCollision(false);
    TArray<uint8> Buffer;
    if (!FFileHelper::LoadFileToArray(Buffer,*(FPaths::ProjectDir()/TEXT("../../build/mino69/mino.bin")))) return;
    FMemoryReader R(Buffer);
    for (int I=0; I<4; ++I)
    {
        auto& P = Parts[I];
        int32 Count = 0;
        R << P.Count << Count;
        if (P.Count<=0 || P.Count>1000 || Count<=0 || Count>2000) return;
        for (int J=0; J<Count; ++J)
        {
            int32 Slot = -1;
            R << Slot;
            if (Slot<0 || Slot>3) return;
            auto& S = Faces[I*4+Slot];
            for (int K=0; K<3; ++K)
            {
                int32 V = -1;
                float U=0, W=0;
                R << V << U << W;
                if (V<0 || V>=P.Count) return;
                S.Indices.Add(S.Source.Add(V));
                S.UV.Emplace(U,W);
            }
        }
        P.Points.SetNumUninitialized(807*P.Count);
        R.Serialize(P.Points.GetData(),P.Points.Num()*sizeof(FVector3f));
    }
    for (auto& P:Parts) R.Serialize(P.Visible,807);
    if (R.IsError() || !R.AtEnd()) return;
    Ready = true;
    SetActorEnableCollision(true);
    Ground(GetActorLocation());
    bPractice=Practice;
    Home=GetActorLocation();
    PlayerStart=Player->GetActorLocation();
    const bool Stone = FParse::Param(FCommandLine::Get(),TEXT("WRStatue"));
    Materials(Stone);
    if (Stone) Enter(Wake);
    else if (FParse::Param(FCommandLine::Get(),TEXT("WRAppear"))) Enter(Appear);
    auto* Fill = NewObject<UPointLightComponent>(this);
    Fill->SetMobility(EComponentMobility::Movable);
    Fill->SetWorldLocation(FVector(16600,460,1260));
    Fill->SetIntensity(25000);
    Fill->SetAttenuationRadius(1800);
    Fill->SetCastShadows(false);
    Fill->RegisterComponent();
}

void AWRMinotaur::DrawPose(int Key)
{
    for (int I=0; I<20; ++I)
    {
        const bool Flying = I>=16;
        int Index = Flying ? I-12 : I;
        auto& S = Faces[Index];
        if (!S.Source.Num()) continue;
        auto& P = Parts[Index/4];
        bool Show = Flying ? Flight>0 : !!P.Visible[Key];
        if (Mesh->GetProcMeshSection(I)) Mesh->SetMeshSectionVisible(I,Show);
        if (!Show) continue;
        auto* Points = P.Points.GetData()+P.Count*(Flying ? 87 : Key);
        TArray<FVector> V,N;
        V.Reserve(S.Source.Num());
        for (int Id:S.Source) V.Add(FVector(Points[Id]));
        if (Flying)
        {
            const FVector Pivot = FBox(V).GetCenter();
            const FVector Local = Mesh->GetComponentTransform().InverseTransformPosition(Axe);
            for (auto& X:V) X = Local+FRotator(Flight*850,0,0).RotateVector(X-Pivot);
        }
        TArray<FVector> Smooth;
        Smooth.Init(FVector::ZeroVector,P.Count);
        for (int J=0; J<V.Num(); J+=3)
        {
            FVector Face = (V[J+2]-V[J])^(V[J+1]-V[J]);
            for (int K=0; K<3; ++K) Smooth[S.Source[J+K]]+=Face;
        }
        for (int Id:S.Source) N.Add(Smooth[Id].GetSafeNormal());
        if (!Mesh->GetProcMeshSection(I) || Mesh->GetProcMeshSection(I)->ProcVertexBuffer.IsEmpty())
            Mesh->CreateMeshSection(I,V,S.Indices,N,S.UV,TArray<FColor>(),TArray<FProcMeshTangent>(),false);
        else Mesh->UpdateMeshSection(I,V,N,S.UV,TArray<FColor>(),TArray<FProcMeshTangent>());
    }
}

void AWRMinotaur::Ground(FVector Position)
{
    FHitResult Hit;
    FCollisionQueryParams Q(NAME_None,false,this);
    Q.AddIgnoredActor(Victim);
    if (GetWorld()->LineTraceSingleByChannel(Hit,Position+FVector(0,0,45),Position-FVector(0,0,480),ECC_Visibility,Q))
        SetActorLocation(Hit.ImpactPoint+FVector(0,0,100),true);
}

void AWRMinotaur::Sound(const TCHAR* Name)
{
    FString Path = FString::Printf(TEXT("/Game/Mino69/mino_%s.mino_%s"),Name,Name);
    UGameplayStatics::PlaySoundAtLocation(this,LoadObject<USoundBase>(nullptr,*Path),GetActorLocation());
    UE_LOG(LogTemp,Display,TEXT("WR mino sound=mino_%s frame=%d"),Name,Clock);
}

void AWRMinotaur::Enter(EPose Next)
{
    Pose = Next;
    Age = 0;
    Fired = Returned = false;
    if (Pose==Throw) { Cooldown = 5; Sound(TEXT("roar")); }
    if (Pose==Wake) Sound(TEXT("statue_appear"));
    if (Pose==Appear) Sound(TEXT("appear"));
    if (Pose==Regen) Sound(TEXT("regeneration"));
}

void AWRMinotaur::WeaponHit(int32 Weapon,int32 Power,UWRWeaponFX* Visuals,USoundBase* BreakSound)
{
    if (!Ready || !Life || Pose==Wake || Pose==Regen) return;
    Life=FMath::Max(0,Life-Power);
    if (!Life) DeadSeconds=0;
    if (!Life && (Weapon==WR::Medusa || Weapon==WR::Acid || Weapon==WR::Bow || Weapon==WR::Atomic))
    {
        FX=Visuals;
        Shatter=BreakSound;
        Effect=Weapon;
        EffectTime=0;
        Flight=0;
        Flame->SetIntensity(0);
        SetActorEnableCollision(false);
        if (Weapon==WR::Medusa) Materials(true);
        return;
    }
    if (Life)
    {
        Sound(TEXT("hit"));
        Enter(Life%2 ? Hurt : Hurt2);
    }
    else
    {
        SetActorEnableCollision(false);
        bool Far = GetDistanceTo(Victim)>350;
        Enter(Far ? Fall : Death);
        Sound(Far ? TEXT("death_2") : TEXT("death_1"));
    }
}

void AWRMinotaur::Respawn()
{
    // Both positions are on the temple floor. Avoid materializing inside the player.
    const FVector Target=Victim->GetActorLocation();
    const FVector Spawn=FVector::DistSquared2D(Target,Home)<FMath::Square(180.) ? PlayerStart : Home;
    SetActorLocationAndRotation(Spawn,FRotator(0,(Target-Spawn).Rotation().Yaw,0));
    Ground(Spawn);
    if (Effect==WR::Medusa) Materials(false);
    Effect=0;
    EffectTime=0;
    Disintegrated=false;
    Mesh->SetRelativeScale3D(FVector::OneVector);
    Mesh->SetVisibility(true);
    FX=nullptr;
    Shatter=nullptr;
    Flight=Cooldown=0;
    Flame->SetIntensity(0);
    Counter=0;
    Life=MaxLife;
    Enter(Idle);
    DrawPose(591);
    SetActorEnableCollision(true);
    Sound(TEXT("regeneration"));
    UE_LOG(LogTemp,Display,TEXT("WR mino respawn frame=%d elapsed=%.3f"),Clock,DeadSeconds);
}

int AWRMinotaur::Advance(float Dt,int Frame)
{
    if (!Ready) return 0;
    Clock = Frame;
    // Count from the lethal hit, including time spent in a special death effect.
    if (!Life && bPractice)
    {
        DeadSeconds+=Dt;
        if (DeadSeconds>=5.0-1.e-6)
        {
            Respawn();
            return 0;
        }
    }
    if (Disintegrated) return 0;
    if (Effect)
    {
        const float Old=EffectTime;
        EffectTime+=Dt;
        const float T=FMath::Min(1.f,EffectTime/(Effect==WR::Bow ? 1.25f : .76f));
        const FVector Center=GetActorLocation();
        const bool Stone=Effect==WR::Medusa;
        if (!Stone)
        {
            const float Swell=Effect==WR::Acid ? 1+.64f*T*T : 1-.7f*T*T;
            Mesh->SetRelativeScale3D(FVector(Swell,Swell,Effect==WR::Atomic ? 1-.96*T : Swell));
            if (IsValid(FX) && int(Old*20)!=int(EffectTime*20))
            {
                const FVector Start=Center+FVector(38*FMath::Sin(T*25),38*FMath::Cos(T*25),60-100*T);
                FX->Trail(Effect,Start,Start+FVector(0,0,45));
            }
        }
        if (T>=1)
        {
            if (IsValid(FX)) FX->Impact(Effect==WR::Atomic ? WR::Bow : Effect,Center,FVector::UpVector);
            if (Stone && Shatter) UGameplayStatics::PlaySoundAtLocation(this,Shatter,Center);
            Mesh->SetVisibility(false);
            Disintegrated=true;
        }
        return 0;
    }
    if (Frame<0) { DrawPose(Pose==Wake ? 418 : 591); return 0; }
    struct FClip { int Start, End; float Duration; int Event; };
    static constexpr FClip Clips[] = {
        {591,625,1.3f,0},{27,45,.7f,0},{46,133,2.5f,88},
        {134,182,1.5f,154},{648,689,1,666},{690,731,1.33f,711},{732,781,1.33f,774},
        {626,647,.7f,0},{782,806,.7f,0},{183,240,2,222},{522,590,1.5f,567},
        {418,522,3,0},{0,26,2,0},{241,417,2.8f,0}
    };
    int Damage = 0;
    const FVector Target = Victim->GetActorLocation();
    const FVector Delta = Target-GetActorLocation();
    const double Range = Delta.Size();
    FHitResult Hit;
    FCollisionQueryParams Q(NAME_None,false,this);
    Q.AddIgnoredActor(Victim);
    const bool Clear = !GetWorld()->LineTraceSingleByChannel(Hit,GetActorLocation()+FVector(0,0,45),Target+FVector(0,0,55),ECC_Visibility,Q);
    if (!Clear && Frame%30==0)
        UE_LOG(LogTemp,Display,TEXT("WR mino blocked %s %s"),*GetNameSafe(Hit.GetActor()),*Hit.Location.ToString());
    Cooldown-=Dt;
    Age+=Dt;
    if (!Life && !bPractice && Age>=Clips[Pose].Duration+2 && FParse::Param(FCommandLine::Get(),TEXT("WRRegen")))
    {
        Life = MaxLife;
        SetActorEnableCollision(true);
        Enter(Regen);
    }
    if (Age>=Clips[Pose].Duration && Life)
    {
        if (Pose==Wake) Materials(false);
        if (Pose==Idle || Pose==Run) Age-=Clips[Pose].Duration;
        else Enter(Idle);
    }
    if (Pose==Idle || Pose==Run)
    {
        if (!Clear || Range>2000)
        {
            if (Pose!=Idle) Enter(Idle);
        }
        else
        {
            SetActorRotation(FRotator(0,Delta.Rotation().Yaw,0));
            if (Range<=180) Enter(EPose(Cut+(Counter++%4)));
            else if (Range>520 && Cooldown<=0) Enter(Throw);
            else
            {
                if (Pose!=Run) Enter(Run);
                Ground(GetActorLocation()+Delta.GetSafeNormal2D()*FMath::Min(570.*Dt,Range-155.));
            }
        }
    }
    const auto& Clip = Clips[Pose];
    int Key = Clip.Start+int(FMath::Min(1.f,Age/Clip.Duration)*(Clip.End-Clip.Start));
    if (Clip.Event && !Fired && Key>=Clip.Event)
    {
        Fired = true;
        if (Pose==Throw)
        {
            Axe = GetActorLocation()+GetActorForwardVector()*85+FVector(0,0,52);
            Velocity = (Target-Axe).GetSafeNormal()*1200;
            Flight = 2;
            Sound(TEXT("ax_fly"));
        }
        else if (!Life) Sound(TEXT("fall"));
        else
        {
            Sound(TEXT("ax_slash"));
            if (Clear && Range<220 && (Delta.GetSafeNormal()|GetActorForwardVector())>.55)
            {
                Damage = 3;
                Sound(TEXT("ax_hit_body"));
            }
        }
    }
    if (Flight>0)
    {
        FVector End = Axe+Velocity*Dt;
        if (GetWorld()->SweepSingleByChannel(Hit,Axe,End,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(16),FCollisionQueryParams(NAME_None,false,this)))
        {
            if (Hit.GetActor()==Victim) Damage+=4;
            Sound(Hit.GetActor()==Victim ? TEXT("ax_hit_body") : TEXT("ax_hit"));
            Flight = 0;
        }
        else Flight-=Dt;
        Axe = End;
        Flame->SetWorldLocation(Axe);
        Flame->SetIntensity(Flight>0 ? 2400 : 0);
    }
    if (Pose==Throw && Key>=119 && !Returned)
    {
        Sound(TEXT("ax_appear"));
        Returned = true;
    }
    DrawPose(Key);
    if (Damage || Frame%30==0)
        UE_LOG(LogTemp,Display,TEXT("WR mino frame=%d key=%d damage=%d pos=%s target=%s"),Frame,Key,Damage,*GetActorLocation().ToString(),*Target.ToString());
    return Damage;
}
