#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WRMinotaur.generated.h"

UCLASS()
class AWRMinotaur : public AActor
{
    GENERATED_BODY()
public:
    AWRMinotaur();
    void Setup(AActor* Player,bool Practice=false);
    int Advance(float Dt,int Frame);
    void WeaponHit(int32 Weapon,int32 Power,class UWRWeaponFX* Visuals,class USoundBase* BreakSound);
private:
    struct FPart
    {
        int32 Count = 0;
        TArray<FVector3f> Points;
        uint8 Visible[807];
    };
    struct FSurface
    {
        TArray<int32> Source, Indices;
        TArray<FVector2D> UV;
    };
    FPart Parts[4];
    FSurface Faces[16];
    UPROPERTY() TObjectPtr<class UProceduralMeshComponent> Mesh;
    UPROPERTY() TObjectPtr<class UPointLightComponent> Flame;
    UPROPERTY() TObjectPtr<AActor> Victim;
    enum EPose { Idle,Run,Throw,Cut,Cut2,Cut3,Cut4,Hurt,Hurt2,Death,Fall,Wake,Appear,Regen };
    EPose Pose = Idle;
    static constexpr int32 MaxLife=4;
    int32 Life = MaxLife, Counter = 0, Clock = 0;
    bool bPractice=false;
    double DeadSeconds=0;
    FVector Home, PlayerStart;
    void Respawn();
    float Age = 0, Cooldown = 0, Flight = 0;
    int32 Effect=0;
    float EffectTime=0;
    bool Disintegrated=false;
    UPROPERTY() TObjectPtr<class UWRWeaponFX> FX;
    UPROPERTY() TObjectPtr<class USoundBase> Shatter;
    bool Ready = false, Fired = false, Returned = false;
    FVector Axe, Velocity;
    void Enter(EPose Next);
    void Sound(const TCHAR* Name);
    void DrawPose(int Key);
    void Materials(bool Stone);
    void Ground(FVector Position);
};
