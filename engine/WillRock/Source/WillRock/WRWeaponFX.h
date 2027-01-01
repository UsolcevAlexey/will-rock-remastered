#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "WRWeaponFX.generated.h"

// World-space particles are advanced by the range after its weapon events.
UCLASS()
class UWRWeaponFX : public UActorComponent
{
    GENERATED_BODY()
public:
    void Advance(float Dt);
    void Muzzle(int32 Slot,const FVector& Origin,const FRotator& Aim);
    void CoolBarrel() { Heat=0; }
    void Eject(int32 Slot,const FVector& Port,const FRotator& Aim);
    void Impact(int32 Slot,const FVector& Pos,const FVector& Normal);
    void Trail(int32 Slot,const FVector& From,const FVector& To);

private:
    struct FParticle
    {
        FVector P, V, Axis;
        FLinearColor Tint;
        float Age, Lifetime, Diameter, Growth, Drag, Accel, Angle, Spin;
        int32 Tile;
    };
    struct FCase
    {
        FVector P, V;
        float Age, Spin, Yaw, Length, Radius;
        bool bShell;
    };
    struct FLayer
    {
        TArray<FVector> Points, Normals;
        TArray<FColor> Colors;
        TArray<FVector2D> UV;
        int32 Capacity = 0;
        bool bShown = false;
        void Reset();
        void Quad(FVector Center, FVector X, FVector Y, FColor Tint, int32 Tile);
        void Upload(class UProceduralMeshComponent* Mesh, int32 Section);
    };
    UPROPERTY() TObjectPtr<class UProceduralMeshComponent> Mesh;
    UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> Lamps;
    FLayer Smoke, Fire, Brass;
    TArray<FParticle> Particles;
    TArray<FCase> Cases;
    FRandomStream Rand{1805};
    float LampTime[2] = {}, LampPower[2] = {};
    FVector Vent=FVector::ZeroVector;
    float Heat=0, WispTime=0;
    bool bTriedSetup = false;
    bool Setup();
    void Pulse(int32 Index,const FVector& P,FLinearColor Color,float Power);
    void Emit(int32 Tile,const FVector& P,const FVector& V,FLinearColor Color,
              float Size,float Lifetime,float Growth=0,float Accel=0,float Drag=0,
              FVector Axis=FVector::ZeroVector);
    void AdvanceBrass(float Dt);
};
