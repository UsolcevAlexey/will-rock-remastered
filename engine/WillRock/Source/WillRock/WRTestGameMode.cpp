#include "WRTestGameMode.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, WillRock, "WillRock");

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
}
