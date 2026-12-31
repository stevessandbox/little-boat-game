#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AquaticLifeTypes.h"
#include "AquaticLifeManager.generated.h"

class UInstancedStaticMeshComponent;

UENUM(BlueprintType)
enum class EAquaticState : uint8 { Wander, Approach, Linger, Flee, Hide, Hunt, Feed, Eaten, Gone };

/** Reference to one fish that goes stale when that fish is eaten. */
struct FAquaticHandle
{
	int32 Index = INDEX_NONE;
	uint32 Generation = 0;
	bool IsSet() const { return Index != INDEX_NONE; }
	void Reset() { Index = INDEX_NONE; }
};

/** Walkable water for one body size. */
struct FAquaticNav
{
	TArray<float> Low;      // lowest allowed centre height
	TArray<int32> Region;   // connected region, -1 if blocked
	float High = 0.f;
	float HalfLength = 30.f, Margin = 0.f;
};

/** Resolved species and profiles shared by a placement's fish. */
struct FAquaticKind
{
	const UAquaticSpecies* Species = nullptr;
	const UAquaticMovementProfile* Move = nullptr;
	const UAquaticBehaviourProfile* Mind = nullptr;
	const UAquaticHabitatDefinition* Home = nullptr;
	int32 Nav = 0;
	FVector2D Center;
	float Radius = 500.f;
	int32 Region = -1;
	FName Label;
	TArray<int32> Features;
};

/** Anything that swims under its own steering: a fish or a school leader. */
struct FAquaticSwimmer
{
	FVector Pos = FVector::ZeroVector;
	FVector Target = FVector::ZeroVector;
	FVector Push = FVector::ZeroVector;
	float Yaw = 0.f, YawRate = 0.f, Pitch = 0.f, Roll = 0.f;
	float Speed = 0.f, WantSpeed = 0.f, Climb = 0.f;
	float SteerYaw = 0.f, SteerZ = 0.f, SteerClock = 0.f;
	float Seed = 0.f;
	float Blocked = 0.f, Side = 1.f, ZBias = 0.f;
	int32 Kind = 0;
	bool bUrgent = false;
	bool bExactZ = false;

	// Shared decision state.
	EAquaticState State = EAquaticState::Wander;
	float StateTime = 0.f, StateLimit = 10.f, ThinkClock = 0.f;
	float Fear = 0.f, Alarm = -1.f, FleeTime = 0.f, Ignore = 0.f;
	FVector Threat = FVector::ZeroVector, ThreatVel = FVector::ZeroVector;
	bool bThreat = false, bShelter = false, bDoomed = false, bRested = false;
	FVector Progress = FVector::ZeroVector;
	float ProgressClock = 0.f;
};

struct FAquaticFish : FAquaticSwimmer
{
	uint32 Generation = 1;
	int32 Batch = 0, Slot = 0, School = INDEX_NONE;
	float Length = 60.f, Visible = 1.f;
	float Phase = 0.f, Swing = 1.f, Bend = 0.f, Gape = 0.f, Gulp = 0.f;
	// Hunting.
	FAquaticHandle Prey;
	int32 HuntedBy = INDEX_NONE;
	float HuntClock = 30.f;
	bool bWillCatch = false, bForced = false;
	FAquaticHandle EatenBy;
	// Schooling.
	int32 Group = 0;
	FVector Offset = FVector::ZeroVector, Vel = FVector::ZeroVector;
	float Lag = 1.f;
	int32 Neighbour = INDEX_NONE;
};

struct FAquaticSchool
{
	TArray<FAquaticSwimmer> Leaders;   // [0] decides for the school
	TArray<int32> Members;
	float Spread = 1.f, WantSpread = 1.f, SpreadClock = 5.f;
	float SplitClock = 15.f, SplitLeft = 0.f;
	float Extent = 100.f;
	TArray<float> FrameYaw;
};

struct FAquaticDisturbance
{
	TWeakObjectPtr<AActor> Actor;
	FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector;
	float Radius = 150.f;
	bool bVirtual = false;
};

struct FAquaticBatch
{
	TArray<FTransform> Transforms;
	TArray<float> Data;
};

USTRUCT(BlueprintType)
struct FAquaticFishInfo
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Index = -1;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Generation = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") FName Species;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") FName Placement;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") EAquaticState State = EAquaticState::Wander;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") FVector Location = FVector::ZeroVector;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") float Yaw = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") float Speed = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") float Length = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") float Fear = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") float Gape = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 School = -1;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Prey = -1;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") bool bSheltering = false;
};

USTRUCT(BlueprintType)
struct FAquaticStats
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Individuals = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 SchoolFish = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Schools = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Batches = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Disturbances = 0;
	/** Independent decision makers currently awake. */
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 ActiveBrains = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") float DecisionsPerSecond = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") float SimulationMs = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") float UploadMs = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Fleeing = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Hunts = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Catches = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Escapes = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Respawns = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") int32 Unstuck = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") float WaterLevel = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Aquatic Life") float Time = 0.f;
};

/** Simulates and draws one population. Place one per region. */
UCLASS()
class AQUATICLIFE_API AAquaticLifeManager : public AActor
{
	GENERATED_BODY()
public:
	AAquaticLifeManager();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aquatic Life") TObjectPtr<UAquaticPopulation> Population;
	/** Leave empty to sample the world with traces around the placements. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aquatic Life") TObjectPtr<UAquaticEnvironment> Environment;
	/** Take the surface height from the native water body. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aquatic Life") bool bUseNativeWater = true;
	/** Treat every actor with a buoyancy component as a boat. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aquatic Life|Boats") bool bAvoidBuoyantActors = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aquatic Life|Boats") FName BoatTag = TEXT("AquaticDisturbance");
	/** Boats slower than this are ignored. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aquatic Life|Boats") float MinBoatSpeed = 60.f;
	/** Decisions per second for each fish or school. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aquatic Life|Cost") float DecisionRate = 6.f;
	/** Groups farther than this from the camera pause. 0 = never. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aquatic Life|Cost") float SleepDistance = 15000.f;

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UFUNCTION(BlueprintCallable, Category = "Aquatic Life") void Rebuild(float PopulationScale = 1.f);
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life") void AddDisturbance(AActor* Actor, float Radius = 150.f);
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life") void RemoveDisturbance(AActor* Actor);
	UFUNCTION(BlueprintPure, Category = "Aquatic Life") FAquaticStats GetStats() const;
	UFUNCTION(BlueprintPure, Category = "Aquatic Life") FAquaticFishInfo GetFish(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Aquatic Life") int32 GetFishCount() const { return Fish.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aquatic Life") FVector GetSchoolCenter(int32 School) const;
	UFUNCTION(BlueprintPure, Category = "Aquatic Life") float GetFloorHeight(FVector Location) const;

	// Review and test controls.
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") void SetPaused(bool bInPaused) { bPaused = bInPaused; }
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") void Advance(float Seconds);
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") void SetAnimationEnabled(bool bEnabled);
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") void SetFishVisible(bool bVisible);
	/** Starts a hunt now. Returns the prey index or -1. */
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") int32 ForceHunt(int32 Predator, int32 Prey, bool bCatch);
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") bool RemovePrey(int32 Index);
	/** Moves one fish, or its whole school, and sends it toward Goal. */
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") bool StageFish(int32 Index, FVector Location, FVector Goal);
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") void SplitSchool(int32 School, float Seconds);
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") void SetVirtualBoat(bool bEnabled, FVector Location, FVector Velocity);
	/** Moves an actor along a straight line for review, then releases it. */
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") void DriveActor(AActor* Actor, FVector From, FVector To, float Speed);
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") void ReleaseActor();
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") FString RunSelfTest(float Seconds);
	/** Same test on the trace-sampled environment used when none is assigned. */
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") FString RunFallbackTest(float Seconds);
	/** Game thread, render thread and GPU time of the last frame in ms. */
	UFUNCTION(BlueprintPure, Category = "Aquatic Life|Review") static FVector GetFrameCosts();
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") static void SetFixedStep(float Fps);
	UFUNCTION(BlueprintCallable, Category = "Aquatic Life|Review") static void CaptureFrame(const FString& Path);

private:
	bool Prepare();
	void Clear();
	int32 NavFor(const FAquaticKind& K);
	int32 Cell(const FVector& P) const;
	FVector CellCenter(int32 C) const;
	float LowAt(const FAquaticNav& N, const FVector& P) const;
	bool Open(const FAquaticKind& K, const FVector& P) const;
	bool PathClear(const FAquaticKind& K, const FVector& A, const FVector& B) const;
	bool NearestOpen(const FAquaticKind& K, FVector& P, float Reach) const;
	float Score(const FAquaticKind& K, const FVector& P) const;
	float PreferredZ(const FAquaticSwimmer& S, const FVector& P, float Bias = 0.f);
	bool PickWander(FAquaticSwimmer& S);
	bool PickFeature(FAquaticSwimmer& S, bool bShelter);
	float Rand(const FVector2D& R) { return Rng.FRandRange(R.X, FMath::Max(R.X, R.Y)); }

	void Step(float Dt);
	void UpdateBoats(float Dt);
	void MoveDriven(float Dt);
	void Sense(FAquaticSwimmer& S, float Dt, int32 Self);
	void Think(FAquaticSwimmer& S, float Dt, int32 Self);
	void Enter(FAquaticSwimmer& S, EAquaticState State, float Limit);
	void Steer(FAquaticSwimmer& S);
	void Swim(FAquaticSwimmer& S, float Dt);
	void Animate(FAquaticFish& F, float Dt);

	bool StartHunt(int32 Predator, int32 Prey, bool bCatch, bool bForced);
	void EndHunt(int32 Predator);
	void UpdateHunt(int32 Predator, float Dt);
	bool Consume(int32 Prey, int32 Predator);
	FAquaticFish* Resolve(const FAquaticHandle& H);
	FVector Mouth(const FAquaticFish& F) const;
	void Respawn(FAquaticFish& F);

	void UpdateSchool(FAquaticSchool& Sc, float Dt);
	void PlaceMember(FAquaticSchool& Sc, FAquaticFish& F);
	void Upload();
	bool Asleep(int32 Kind) const { return Sleeping.IsValidIndex(Kind) && Sleeping[Kind]; }

	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Components;
	UPROPERTY(Transient) TObjectPtr<UAquaticEnvironment> Env;

	TArray<FAquaticNav> Navs;
	TArray<FAquaticKind> Kinds;
	TArray<FAquaticFish> Fish;
	TArray<FAquaticSchool> Schools;
	TArray<FAquaticBatch> Batches;
	TArray<FAquaticDisturbance> Boats;
	TArray<int32> Individuals, Predators;
	TArray<bool> Sleeping;
	FRandomStream Rng;
	FAquaticStats Stats;
	float Water = 0.f, Clock = 0.f, LastHunt = -1000.f, SleepClock = 0.f;
	int32 ActiveHunts = 0, Decisions = 0;
	float DecisionWindow = 0.f;
	bool bPaused = false, bTesting = false;

	TWeakObjectPtr<AActor> Driven;
	FVector DriveTo, DriveVel, DriveHome;
	FRotator DriveHomeRot;
	bool bDrivePhysics = false;
};
