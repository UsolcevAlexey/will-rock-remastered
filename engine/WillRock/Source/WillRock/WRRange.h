#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "WRRange.generated.h"

UCLASS()
class AWRRangeMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    AWRRangeMode();
};

UCLASS()
class AWRRangeHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
};

UCLASS()
class AWRRangePlayer : public ACharacter
{
    GENERATED_BODY()
public:
    AWRRangePlayer();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
private:
    friend class AWRRangeHUD;
    UPROPERTY() TObjectPtr<class UWRCanyonAir> Air;
    UPROPERTY() TObjectPtr<class UCameraComponent> Camera;
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> Arms;
    UPROPERTY() TObjectPtr<class UPointLightComponent> Flash;
    UPROPERTY() TArray<TObjectPtr<class UAnimSequence>> Clips;
    UPROPERTY() TObjectPtr<class USoundBase> Shot;
    UPROPERTY() TObjectPtr<class USoundBase> Reload;
    enum EClip { Idle, Run, Fire, Recover, EmptyReload, TacticalReload };
    static constexpr int32 Capacity = 14;
    int32 Ammo = Capacity;
    int32 Frame = -45;
    int32 Clip = -1;
    float Phase = 0;
    float SinceShot = 10;
    UPROPERTY() TObjectPtr<class AWRMinotaur> Enemy;
    bool bFight = false;
    int32 Health = 100;
    bool bReel = false;
    bool bOutdoorReplay = false;
    bool bDetailTour = false;
    bool bHit = false;
    bool bPendingReload = false;
    FVector Impact = FVector::ZeroVector;
    UPROPERTY() TObjectPtr<USkeletalMesh> ColtModel;
    UPROPERTY() TObjectPtr<USkeletalMesh> ShovelModel;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> ShovelClips;
    UPROPERTY() TArray<TObjectPtr<USoundBase>> ShovelSounds;
    enum class EShovel { Rest, Move, Swing, Lower, Raise, Off };
    EShovel Shovel = EShovel::Off;
    float ShovelTime = 0;
    void LoadShovel();
    void PlayShovel(EShovel Next);
    void TickShovel(float Dt,bool Attack,bool Lower);
    void Shoot();
    void PlayClip(EClip Next);
};
