#include "WRTestGameMode.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Modules/ModuleManager.h"
#include "Animation/AnimSequence.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "InputCoreTypes.h"
#include "UnrealClient.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, WillRock, "WillRock");

namespace
{
    // Match the local template's clip order and durations in milliseconds.
    struct FPreviewClip { const TCHAR* Name; int32 Ms; FKey Key; };
    const FPreviewClip Preview[] = {
        {TEXT("IDLE"), 1000, EKeys::One}, {TEXT("RUN"), 1000, EKeys::Two},
        {TEXT("SHOOT"), 150, EKeys::Three}, {TEXT("RECHARGE"), 2230, EKeys::Four},
        {TEXT("TAKE_OFF"), 660, EKeys::Five}, {TEXT("PUT_ON"), 660, EKeys::Six},
        {TEXT("PREPARE_TO_SHOOT"), 130, EKeys::Seven}, {TEXT("FORCE_RECHARGE"), 2230, EKeys::Eight}
    };
}

AWRTestGameMode::AWRTestGameMode()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = false;
}

void AWRTestGameMode::StartPlay()
{
    Super::StartPlay();
    const APlayerController* Player = GetWorld()->GetFirstPlayerController();
    if (Player && Player->GetPawn())
    {
        UE_LOG(LogTemp, Display, TEXT("WR test ready on %s with a possessed pawn"), *GetWorld()->GetMapName());
    }
    else
    {
        UE_LOG(LogTemp, Error, TEXT("WR test failed to spawn a local player"));
    }
    if (!Player || !FParse::Param(FCommandLine::Get(), TEXT("WRHands")) ||
        !GetWorld()->GetMapName().EndsWith(TEXT("View_IDLE")))
    {
        return;
    }
    for (TActorIterator<ASkeletalMeshActor> It(GetWorld()); It; ++It)
    {
        Arms = It->GetSkeletalMeshComponent();
        break;
    }
    if (!Arms || !Arms->GetSkeletalMeshAsset()) return;
    const FString Folder = FPaths::GetPath(Arms->GetSkeletalMeshAsset()->GetPathName());
    for (const auto& Clip : Preview)
    {
        FString Path = FString::Printf(TEXT("%s/SK_FPArmature_%s.SK_FPArmature_%s"), *Folder, Clip.Name, Clip.Name);
        UAnimSequence* Seq = LoadObject<UAnimSequence>(nullptr, *Path);
        if (!Seq || Seq->GetSkeleton() != Arms->GetSkeletalMeshAsset()->GetSkeleton()) return;
        Clips.Add(Seq);
    }
    bReel = FParse::Param(FCommandLine::Get(), TEXT("WRReel"));
    Arms->AddTickPrerequisiteActor(this);
    SetActorTickEnabled(true);
}

void AWRTestGameMode::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    APlayerController* PC = GetWorld()->GetFirstPlayerController();
    if (!PC || !Arms || Clips.Num() != UE_ARRAY_COUNT(Preview)) return;
    int32 Next = FMath::Max(0, Current);
    Elapsed += DeltaSeconds;
    if (bReel)
    {
        // Deterministic silent preview. One sample per frame at 30 fps.
        constexpr int32 Order[] = {0, 1, 2, 6, 3, 4, 5, 7, 0};
        int32 Frame = FMath::Max(0, CaptureFrame);
        for (int32 Index : Order)
        {
            const int32 Count = FMath::RoundToInt(Preview[Index].Ms * .03f);
            if (Frame < Count)
            {
                Next = Index;
                Elapsed = Frame / 30.f;
                if (CaptureFrame >= 0)
                {
                    const bool bDetail = GetWorld()->GetPackage()->GetName().Contains(TEXT("/FP53/"));
                    FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("%s%04d.png"), bDetail ? TEXT("Hands") : TEXT("Arms"), CaptureFrame), false, false);
                }
                break;
            }
            Frame -= Count;
        }
        ++CaptureFrame;
    }
    else
    {
        if (Elapsed * 1000 >= Preview[Next].Ms)
        {
            Next = Next == 2 ? 6 : Next == 4 ? 5 : Next == 1 ? 1 : 0;
            Elapsed = 0;
        }
        for (int32 I = 0; I < Clips.Num(); ++I)
        {
            if (PC->WasInputKeyJustPressed(Preview[I].Key))
            {
                Next = I;
                Elapsed = 0;
            }
        }
    }
    if (Current != Next)
    {
        Current = Next;
        Arms->SetAnimation(Clips[Current]);
        Arms->Stop();
        UE_LOG(LogTemp, Display, TEXT("WR preview %s"), Preview[Current].Name);
    }
    // Step on source keys so binary visibility tracks never smear across the view.
    const float Time = Clips[Current]->GetPlayLength() * FMath::Clamp(Elapsed*1000 / Preview[Current].Ms, 0.f, 1.f);
    Arms->SetPosition(FMath::RoundToInt(Time*60.f)/60.f, false);
}
