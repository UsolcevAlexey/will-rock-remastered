#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "WRTestGameMode.generated.h"

UCLASS()
class AWRTestGameMode : public AGameModeBase
{
    GENERATED_BODY()

public:
    AWRTestGameMode();
    virtual void StartPlay() override;
    virtual void Tick(float DeltaSeconds) override;

private:
    UPROPERTY(Transient)
    TObjectPtr<class USkeletalMeshComponent> Arms;
    UPROPERTY(Transient)
    TArray<TObjectPtr<class UAnimSequence>> Clips;
    int32 Current = INDEX_NONE;
    int32 CaptureFrame = -10;
    float Elapsed = 0;
    bool bReel = false;
};
