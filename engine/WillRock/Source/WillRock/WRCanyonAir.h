#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "WRCanyonAir.generated.h"

UCLASS()
class UWRCanyonAir : public UActorComponent
{
    GENERATED_BODY()
public:
    void Initialize();
    void Advance(float Dt, int32 Frame, const FVector& Eye, bool bWalking);
private:
    UPROPERTY() TObjectPtr<class UInstancedStaticMeshComponent> Motes;
    UPROPERTY() TObjectPtr<class UInstancedStaticMeshComponent> Wisps;
    UPROPERTY() TObjectPtr<class UInstancedStaticMeshComponent> Rays;
    UPROPERTY() TArray<TObjectPtr<class USoundWave>> Effects;
    TArray<FVector> Seeds;
    TArray<FTransform> Instances;
    FVector LastPosition;
    double Time = 0;
    float Distance = 0;
    int32 Step = 0;
    double NextGust = 3.5;
};
