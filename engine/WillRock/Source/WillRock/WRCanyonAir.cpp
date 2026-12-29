#include "WRCanyonAir.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundWave.h"

void UWRCanyonAir::Initialize()
{
    UWorld* World = GetWorld();
    TActorIterator<AExponentialHeightFog> It(World);
    AExponentialHeightFog* Fog = It ? *It : World->SpawnActor<AExponentialHeightFog>();
    auto* Haze = Fog->GetComponent();
    Haze->SetMobility(EComponentMobility::Movable);
    Haze->SetFogDensity(.027f);
    Haze->SetFogHeightFalloff(.21f);
    Haze->SetFogInscatteringColor(FLinearColor(.61f,.48f,.34f));
    Haze->SetFogMaxOpacity(.56f);
    Haze->SetStartDistance(350);
    Haze->SetVolumetricFog(true);
    Haze->SetVolumetricFogDistance(13500);
    Haze->SetVolumetricFogAlbedo(FColor(255,235,202));
    Haze->SetVolumetricFogScatteringDistribution(.38f);
    Haze->SetVolumetricFogExtinctionScale(1.05f);
    for (TActorIterator<ADirectionalLight> Light(World); Light; ++Light)
    {
        auto* Sun = Light->FindComponentByClass<UDirectionalLightComponent>();
        if (Sun && Sun->CastShadows) Sun->SetVolumetricScatteringIntensity(1.7f);
    }

    auto* Plane = LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane"));
    auto MakeLayer = [&](const TCHAR* Name,int32 Count)
    {
        auto* Layer = NewObject<UInstancedStaticMeshComponent>(GetOwner());
        Layer->SetMobility(EComponentMobility::Movable);
        Layer->SetAbsolute(true,true,true);
        Layer->SetStaticMesh(Plane);
        Layer->SetCastShadow(false);
        Layer->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Layer->SetCanEverAffectNavigation(false);
        Layer->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Air67/%s.%s"),Name,Name)));
        Layer->RegisterComponent();
        Instances.Init(FTransform::Identity,Count);
        Layer->AddInstances(Instances,false,true,false);
        return Layer;
    };
    Motes = MakeLayer(TEXT("M_Dust"),560);
    Wisps = MakeLayer(TEXT("M_Wisp"),20);
    Rays = MakeLayer(TEXT("M_Ray"),5);
    FRandomStream Random(6701);
    for (int32 I=0; I<580; ++I)
        Seeds.Add(FVector(Random.FRand(),Random.FRand(),Random.FRand()));
    LastPosition = GetOwner()->GetActorLocation();
    for (const TCHAR* Sound : {TEXT("ambient_draught_loop"),TEXT("ambient_draught"),TEXT("player_step_gravel_1"),TEXT("player_step_gravel_2")})
    {
        auto* Wave = LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("/Game/Air67/%s.%s"),Sound,Sound));
        if (!Wave) return;
        Effects.Add(Wave);
    }
    UGameplayStatics::SpawnSound2D(this,Effects[0],.36f);
    UE_LOG(LogTemp,Display,TEXT("WR air ready: 585 instances, wind and gravel"));
}

void UWRCanyonAir::Advance(float Dt,int32 Frame,const FVector& Eye,bool bWalking)
{
    Time += Dt;
    const FVector Position = GetOwner()->GetActorLocation();
    if (Effects.Num()==4)
    {
        if (Time>=NextGust)
        {
            UGameplayStatics::PlaySound2D(this,Effects[1],.26f);
            UE_LOG(LogTemp,Display,TEXT("WR gust frame=%d"),Frame);
            NextGust += 8.7;
        }
        if (bWalking) Distance += FVector::Dist2D(Position,LastPosition);
        else Distance = 0;
        if (Distance>=290)
        {
            Distance = FMath::Fmod(Distance,290.f);
            const int32 Index = 2+Step++%2;
            UGameplayStatics::PlaySound2D(this,Effects[Index],.63f);
            UE_LOG(LogTemp,Display,TEXT("WR gravel frame=%d sound=%d"),Frame,Index-1);
        }
    }
    LastPosition = Position;
    const double Wind = 64*Time+22*FMath::Sin(Time*1.6);
    // Wrap a world-space volume around the camera. Particles retain their
    // positions during camera movement and fade at the edges of the volume.
    Instances.Reset();
    for (int32 I=0; I<560; ++I)
    {
        const FVector S = Seeds[I];
        FVector P(S.X*2100+Time*19, S.Y*2100+Wind, S.Z*970+26*FMath::Sin(Time+I));
        FVector D = P-Eye;
        D.X -= 2100*FMath::RoundToDouble(D.X/2100);
        D.Y -= 2100*FMath::RoundToDouble(D.Y/2100);
        D.Z -= 970*FMath::RoundToDouble(D.Z/970);
        const double Fade = FMath::Clamp(FMath::Min3((D.Size()-70)/110,(1050-D.Size())/210,(485-FMath::Abs(D.Z))/110),0.,1.);
        const double Size = .001+Fade*(.003+.015*S.Y*S.Y)*(.76+.24*FMath::Sin(I+Time*2));
        Instances.Emplace(FRotationMatrix::MakeFromZ(-D).ToQuat(),Eye+D,FVector(Size,Size,1));
    }
    Motes->BatchUpdateInstancesTransforms(0,Instances,true,true,true);
    Instances.Reset();
    for (int32 I=560; I<580; ++I)
    {
        const FVector S = Seeds[I];
        const double T = FMath::Frac(S.Y+Time*.065);
        const double Scale = FMath::Square(FMath::Sin(PI*T));
        const FVector P(600+S.X*3000,-1250+2500*T,-123+S.Z*175+35*FMath::Sin(Time+I));
        Instances.Emplace(FRotationMatrix::MakeFromZX(Eye-P,FVector::RightVector).ToQuat(),P,FVector(1+8*Scale,.1+1.6*Scale,1));
    }
    Wisps->BatchUpdateInstancesTransforms(0,Instances,true,true,true);
    // Soft streaks along the existing sun direction complement volumetric shadows.
    const FVector Sun = FRotator(-48,-34,0).Vector();
    Instances.Reset();
    for (int32 I=0; I<5; ++I)
    {
        const FVector P(3200+I*520,1350-I*490+30*FMath::Sin(.4*Time+I),1320+I*90);
        const double Width = (I%2 ? 2.2 : 5.2)*(.94+.06*FMath::Sin(Time+I));
        Instances.Emplace(FRotationMatrix::MakeFromYZ(Sun,Eye-P).ToQuat(),P,FVector(Width,40,1));
    }
    Rays->BatchUpdateInstancesTransforms(0,Instances,true,true,true);
}
