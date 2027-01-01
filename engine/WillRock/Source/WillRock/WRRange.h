#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "WRArsenal.h"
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
    UPROPERTY() TObjectPtr<class UWRWeaponFX> FX;
    UPROPERTY() TArray<TObjectPtr<USkeletalMesh>> Models;
    UPROPERTY() TArray<TObjectPtr<class UAnimSequence>> Animations;
    UPROPERTY() TMap<FString,TObjectPtr<class USoundBase>> Audio;
    UPROPERTY() TMap<int32,TObjectPtr<class UStaticMesh>> Props;
    UPROPERTY() TObjectPtr<class UAudioComponent> Motor;
    UPROPERTY() TObjectPtr<class AWRMinotaur> Enemy;

    WR::Arsenal Kit;
    int32 Frame=-45, Health=100;
    bool bFight=false, bReel=false, bOutdoorReplay=false, bDetailTour=false, bZoom=false;
    float BaseFov=90;
    struct FFlight
    {
        WR::Weapon Type;
        FVector Position, Velocity;
        float Age=0;
        bool Planted=false;
        TWeakObjectPtr<class UStaticMeshComponent> Prop;
        TWeakObjectPtr<class UAudioComponent> Loop;
    };
    TArray<FFlight> Flights;
    void LoadArsenal();
    static FRotator MouseLook(FRotator Aim,float X,float Y);
    void EquipPose();
    void AdvanceWeapons(float Dt,WR::Input Input,bool AimHeld);
    void Cue(WR::Weapon W,const TCHAR* Name,const FVector* At=nullptr);
    USoundBase* Recording(WR::Weapon W,const TCHAR* Name) const;
    void FireWeapon();
    void AdvanceFlights(float Dt);
    void Strike(WR::Weapon W,AActor* Actor,const FVector& Point,int32 Power);
    void Detonate(WR::Weapon W,const FVector& Point,const FVector& Normal,AActor* Direct);
    void StopMotor();
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    friend class FWRArsenalTest;
};
