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
    UPROPERTY() TObjectPtr<USkeletalMesh> ShotgunModel;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> ShotgunClips;
    UPROPERTY() TArray<TObjectPtr<USoundBase>> ShotgunSounds;
    enum class EShotgun { Rest, Move, Blast, Load, Lower, Raise, Inspect, Off };
    EShotgun Shotgun = EShotgun::Off;
    float ShotgunTime = 0;
    int32 RestCycles = 0;
    static constexpr int32 TubeSize = 6;
    int32 Shells = TubeSize;
    int32 WantedWeapon = 2;
    void LoadShotgun();
    void PlayShotgun(EShotgun Next);
    void TickShotgun(float Dt,bool Attack,bool Recharge);
    void Blast();
    UPROPERTY() TObjectPtr<USkeletalMesh> MachineModel;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> MachineClips;
    UPROPERTY() TArray<TObjectPtr<USoundBase>> MachineSounds;
    enum class EMachine { Rest, Move, Shot, Lower, Raise, Off };
    EMachine Machine = EMachine::Off;
    float MachineTime = 0;
    int32 MachineRounds = 100; // Local test pool until campaign pickups are available.
    void LoadMachine();
    void PlayMachine(EMachine Next);
    void TickMachine(float Dt,bool Attack);
    UPROPERTY() TObjectPtr<USkeletalMesh> CrossbowModel;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> BowClips;
    UPROPERTY() TArray<TObjectPtr<USoundBase>> BowSounds;
    enum class EBow { Rest, Move, Release, Replace, Lower, Raise, Refill, Cock, LowerEmpty, Off };
    EBow Bow = EBow::Off;
    static constexpr int32 BoltCapacity = 7; // Six visible spares and one on the rail.
    int32 Bolts = BoltCapacity;
    float BowTime = 0;
    float BaseFov = 90;
    bool bBowZoom = false;
    void LoadCrossbow();
    void PlayBow(EBow Next);
    void TickBow(float Dt,bool Attack,bool ReloadPressed,bool AimHeld);
    UPROPERTY() TObjectPtr<USkeletalMesh> BombModel;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> BombClips;
    UPROPERTY() TArray<TObjectPtr<USoundBase>> BombSounds;
    UPROPERTY() TObjectPtr<class UStaticMeshComponent> ThrownBomb;
    enum class EBomb { Rest, Move, Throw, Lower, Raise, Next, Empty, Off };
    EBomb Bomb = EBomb::Off;
    int32 BombCount = 5; // Temporary range inventory.
    float BombTime = 0;
    float FlightTime = 0;
    float BurstAge = 1;
    FVector BombOrigin = FVector::ZeroVector;
    FVector BombTravel = FVector::ZeroVector;
    FVector BurstPosition = FVector::ZeroVector;
    void LoadBomb();
    void PlayBomb(EBomb State);
    void TickBomb(float Dt,bool Attack);
    void ReleaseBomb();
    void TickThrownBomb(float Dt);
    UPROPERTY() TObjectPtr<USkeletalMesh> MinigunPreviewModel;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> MinigunPreviewClips;
    UPROPERTY() TArray<TObjectPtr<USoundBase>> MinigunPreviewSounds;
    enum class EMinigunPreview { Rest, Move, Begin, Loop, End, Inspect, Lower, Raise, Empty, ForceInspect, Off };
    EMinigunPreview MngPreview = EMinigunPreview::Off;
    float MngPreviewTime = 0;
    UPROPERTY() TObjectPtr<class UAudioComponent> MinigunAudio;
    UPROPERTY() TObjectPtr<USkeletalMesh> BazookaPreviewModel;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> BazookaPreviewClips;
    UPROPERTY() TObjectPtr<USoundBase> BazookaPreviewCue;
    enum class EBazookaPreview { Rest, Move, Action, Lower, Raise, Off };
    EBazookaPreview BskPreview = EBazookaPreview::Off;
    float BskTime = 0;
    void LoadBazookaPreview();
    void PlayBazookaPreview(EBazookaPreview State);
    void TickBazookaPreview(float Dt,bool Animate);
    UPROPERTY() TObjectPtr<USkeletalMesh> AcidPreviewModel;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> AcidPreviewClips;
    UPROPERTY() TArray<TObjectPtr<USoundBase>> AcidPreviewSounds;
    enum class EAcidPreview { Rest, Move, Action, Lower, Raise, Reload, ForceReload, LowerEmpty, Off };
    EAcidPreview AcidPreview = EAcidPreview::Off;
    float AcidTime = 0;
    void LoadAcidPreview();
    void PlayAcidPreview(EAcidPreview State);
    void TickAcidPreview(float Dt,bool Animate,bool ReloadRequested,bool Alternate);
    UPROPERTY() TObjectPtr<USkeletalMesh> MedusaPreviewModel;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> MedusaPreviewClips;
    UPROPERTY() TArray<TObjectPtr<USoundBase>> MedusaPreviewSounds;
    enum class EMedusaPreview { Rest, Move, Action, Lower, Raise, Reload, AlternateIdle, Off };
    EMedusaPreview MedusaPreview = EMedusaPreview::Off;
    float MedusaTime = 0;
    void LoadMedusaPreview();
    void PlayMedusaPreview(EMedusaPreview State);
    void TickMedusaPreview(float Dt,bool Animate,bool ReloadRequested);
    UPROPERTY() TObjectPtr<USkeletalMesh> AtomicPreviewModel;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> AtomicPreviewClips;
    UPROPERTY() TArray<TObjectPtr<USoundBase>> AtomicPreviewSounds;
    enum class EAtomicPreview
    {
        Rest, Move, Action, Lower, Raise, Reload, ForceReload, Feed, LowerEmpty, Prepare, Wait, Off
    };
    EAtomicPreview AtomicPreview = EAtomicPreview::Off;
    float AtomicTime = 0;
    void LoadAtomicPreview();
    void PlayAtomicPreview(EAtomicPreview State);
    void TickAtomicPreview(float Dt,bool Animate,bool ReloadRequested,bool Alternate);
    void LoadMinigunPreview();
    void PlayMinigunPreview(EMinigunPreview State);
    void TickMinigunPreview(float Dt,bool Animate,bool Inspect);
    void Shoot();
    void PlayClip(EClip Next);
};
