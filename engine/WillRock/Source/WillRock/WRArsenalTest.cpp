#include "WRRange.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "WRMinotaur.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Engine/Engine.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "Misc/AutomationTest.h"
#include "ProceduralMeshComponent.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWRArsenalTest,"WillRock.Arsenal.Integration",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FWRArsenalTest::RunTest(const FString&)
{
    UWorld* World=UWorld::CreateWorld(EWorldType::EditorPreview,false);
    if (!TestNotNull(TEXT("Transient preview world"),World)) return false;
    GEngine->CreateNewWorldContext(EWorldType::EditorPreview).SetCurrentWorld(World);
    auto Cleanup=[&]()
    {
        GEngine->DestroyWorldContext(World);
        World->DestroyWorld(false);
    };
    auto* P=World->SpawnActor<AWRRangePlayer>();
    P->LoadArsenal();
    auto& Kit=P->Kit;
    for (auto W:WR::Order)
        TestTrue(ANSI_TO_TCHAR(WR::Table[W].Label),Kit.Available[W]);
    TestEqual(TEXT("Source sounds"),P->Audio.Num(),50);
    TestEqual(TEXT("Projectile models"),P->Props.Num(),3);
    if (HasAnyErrors()) { Cleanup(); return false; }
    P->Arms->SetAnimationMode(EAnimationMode::AnimationSingleNode);
    P->EquipPose();
    auto Step=[&](int Frames,bool Attack=false,bool Reload=false,bool Zoom=false)
    {
        for (int I=0; I<Frames; ++I)
            P->AdvanceWeapons(1.f/60,{Attack,Reload && I==0,false},Zoom);
    };
    auto Box=[&](FVector Point,FVector Size,bool Bull)
    {
        auto* Actor=World->SpawnActor<AActor>();
        auto* Shape=NewObject<UBoxComponent>(Actor);
        Actor->SetRootComponent(Shape);
        Shape->SetBoxExtent(Size);
        Shape->SetCollisionProfileName(TEXT("BlockAll"));
        Shape->SetWorldLocation(Point);
        Shape->RegisterComponent();
        if (Bull) Actor->Tags.Add(TEXT("Bull"));
        return Actor;
    };
    const FVector Eye=P->Camera->GetComponentLocation();
    for (auto W:WR::Order)
    {
        const FString Name=ANSI_TO_TCHAR(WR::Table[W].Label);
        Kit.Select(W);
        Step(180);
        TestTrue(Name+TEXT(" equipped"),Kit.Active==W && Kit.Free() &&
            P->Arms->GetSkeletalMeshAsset()==P->Models[W].Get());
        auto* Instance=P->Arms->GetSingleNodeInstance();
        TestTrue(Name+TEXT(" active animation"),Instance &&
            Instance->GetCurrentAsset()==P->Animations[int(W)*WR::Actions+Kit.State].Get());
        if (W==WR::Bow)
        {
            Step(2,false,false,true);
            TestTrue(TEXT("Zoom"),P->bZoom && P->Camera->FieldOfView<90);
        }
        auto* Target=Box(Eye+FVector(W==WR::Shovel ? 135 : 480,0,0),FVector(10,110,110),true);
        AActor* Behind=nullptr;
        AActor* Wall=nullptr;
        AActor* Protected=nullptr;
        if (W==WR::Medusa)
        {
            Behind=Box(Eye+FVector(700,0,0),FVector(15),true);
            Wall=Box(Eye+FVector(800,0,0),FVector(20),false);
            Protected=Box(Eye+FVector(900,0,0),FVector(15),true);
        }
        const int Before=Kit.Loaded[W];
        Step(W==WR::Mini ? 31 : W==WR::Atomic ? 48 : 1,true);
        if (W==WR::Atomic)
            TestTrue(TEXT("Charging consumes nothing"),Kit.State==WR::Wait && Kit.Loaded[W]==Before);
        Step(9);
        if (W==WR::Colt)
        {
            auto* FX=P->FindComponentByClass<UProceduralMeshComponent>();
            TestTrue(TEXT("Smoke and casing geometry"),FX && FX->IsMeshSectionVisible(0) && FX->IsMeshSectionVisible(2));
        }
        Step(205);
        TestFalse(Name+TEXT(" target remains"),IsValid(Target));
        if (IsValid(Target)) Target->Destroy();
        if (W==WR::Medusa)
        {
            TestTrue(TEXT("Beam pierces targets up to the wall"),!IsValid(Behind) && IsValid(Protected));
            Wall->Destroy();
            if (IsValid(Protected)) Protected->Destroy();
        }
        if (W==WR::Colt)
        {
            auto* FX=P->FindComponentByClass<UProceduralMeshComponent>();
            TestTrue(TEXT("Smoke and casing expire"),FX && !FX->IsMeshSectionVisible(0) && !FX->IsMeshSectionVisible(2));
        }
        TestTrue(Name+TEXT(" returns to rest"),Kit.Free() && !P->bZoom);
        TestEqual(Name+TEXT(" ammo"),Kit.Loaded[W],Before-(W==WR::Shovel ? 0 : 1));
        TestEqual(Name+TEXT(" impact cleanup"),P->Flights.Num(),0);
        if (Kit.CanReload())
        {
            const int Pool=Kit.Spare[W];
            Step(245,false,true);
            TestEqual(Name+TEXT(" reload"),Kit.Loaded[W],Before);
            TestEqual(Name+TEXT(" reserve"),Kit.Spare[W],Pool<0 ? Pool : Pool-1);
        }
    }
    Kit.Select(WR::Mine);
    Step(180);
    Box(Eye+FVector(700,0,-140),FVector(1300,500,10),false);
    Step(1,true);
    Step(200);
    if (TestTrue(TEXT("Mine settles"),P->Flights.Num()==1 && P->Flights[0].Planted))
    {
        const FVector Site=P->Flights[0].Position;
        auto* Victim=Box(Site+FVector(110,0,40),FVector(10),true);
        Box(Site+FVector(-50,0,40),FVector(6,70,80),false);
        auto* Covered=Box(Site+FVector(-110,0,40),FVector(10),true);
        Step(2);
        TestTrue(TEXT("Proximity activation"),!IsValid(Victim) && P->Flights.IsEmpty());
        TestTrue(TEXT("Cover blocks splash"),IsValid(Covered));
    }
    const auto Look=P->MouseLook(FRotator::ZeroRotator,10,10);
    TestTrue(TEXT("Mouse up raises pitch with equal gain on both axes"),
        FMath::IsNearlyEqual(Look.Pitch,1.8) && FMath::IsNearlyEqual(Look.Yaw,1.8));
    TestTrue(TEXT("Mouse down lowers pitch"),P->MouseLook(Look,0,-20).Pitch<0);
    TestTrue(TEXT("Vertical limits"),P->MouseLook(Look,0,1000).Pitch==85 &&
        P->MouseLook(Look,0,-1000).Pitch==-85);

    auto* M=World->SpawnActor<AWRMinotaur>(FVector(-600,0,100),FRotator::ZeroRotator);
    M->Setup(P,true);
    M->Advance(.016f,-1);
    auto* Skin=M->FindComponentByClass<UProceduralMeshComponent>();
    TestTrue(TEXT("Local enemy ready"),M->GetActorEnableCollision() && Skin && Skin->GetNumSections()>0);
    const auto Home=M->GetActorLocation();
    auto* Flesh=Skin->GetMaterial(0);
    int Frame=0;
    for (auto W:{WR::Colt,WR::Bow,WR::Acid,WR::Medusa,WR::Atomic,WR::Colt})
    {
        P->Strike(W,M,M->GetActorLocation(),3);
        TestTrue(TEXT("Full health after every respawn"),M->GetActorEnableCollision());
        P->Strike(W,M,M->GetActorLocation(),1);
        TestFalse(TEXT("Defeated enemy stops blocking fire"),M->GetActorEnableCollision());
        const int Hz=W==WR::Colt ? 30 : W==WR::Acid ? 144 : 60;
        for (int I=1; I<5*Hz; ++I) M->Advance(1.f/Hz,Frame++);
        TestFalse(TEXT("No early respawn"),M->GetActorEnableCollision());
        if (W!=WR::Colt) TestFalse(TEXT("Terminal effect finishes"),Skin->IsVisible());
        M->Advance(1.f/Hz,Frame++);
        TestTrue(TEXT("Hittable at five seconds"),M->GetActorEnableCollision() && Skin->IsVisible());
        TestTrue(TEXT("Restored enemy"),M->GetActorLocation().Equals(Home) &&
            Skin->GetRelativeScale3D().Equals(FVector::OneVector) && Skin->GetMaterial(0)==Flesh);
    }
    M->Destroy();
    Cleanup();
    return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWRClockTest,"WillRock.Arsenal.Transitions",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FWRClockTest::RunTest(const FString&)
{
    for (int Hz:{30,60,144})
    {
        WR::Arsenal Kit;
        for (auto W:WR::Order) Kit.Available[W]=true;
        int Shots=0, Shells=0, Refills=0;
        auto Step=[&](int Frames,bool Fire=false,bool Reload=false)
        {
            for (int I=0; I<Frames; ++I)
                Kit.Advance(1./Hz,{Fire,Reload && !I,false},[&](WR::Event Event)
                {
                    Shots+=Event==WR::Discharge;
                    Shells+=Event==WR::Casing;
                    Refills+=Event==WR::Refilled;
                });
        };
        Step(1,true);
        Step(3*Hz,false,true);
        TestTrue(TEXT("Colt queues reload through recoil"),Shots==1 && Shells==1 && Refills==1 && Kit.Loaded[WR::Colt]==14);
        Kit.Select(WR::Mini);
        Step(2*Hz);
        Kit.Loaded[WR::Mini]=4;
        Step(Hz,true);
        Step(4*Hz);
        TestTrue(TEXT("Minigun fires exactly four shots and refills"),Shots==5 && Shells==5 && Refills==2 &&
            Kit.Loaded[WR::Mini]==100 && Kit.Spare[WR::Mini]==200 && Kit.Free());
        Kit.Select(WR::Lewis);
        Step(3*Hz);
        Step(2*Hz,true);
        TestEqual(TEXT("Automatic fire cadence"),Kit.Loaded[WR::Lewis],79);
        Step(Hz);
        Kit.Loaded[WR::Lewis]=1;
        Step(1,true);
        Step(2*Hz);
        TestTrue(TEXT("Empty pool falls back to Colt"),Kit.Active==WR::Colt && Kit.Free());
        Kit.Cycle(1);
        Kit.Cycle(1);
        TestTrue(TEXT("Skip depleted weapon"),Kit.Wanted==WR::Bow);
        Kit.Select(WR::Atomic);
        Step(2*Hz);
        Step(Hz,true);
        Kit.Select(WR::Shovel);
        Step(2*Hz);
        TestTrue(TEXT("Holster cancels charge"),Kit.Active==WR::Shovel && Kit.Loaded[WR::Atomic]==4);
    }
    return !HasAnyErrors();
}
#endif
