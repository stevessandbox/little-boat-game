#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LandWildlifeTypes.h"
#include "LandWildlifeManager.generated.h"

class UInstancedStaticMeshComponent;

UENUM(BlueprintType)
enum class ELandState : uint8 { Wander, Pause, Forage, Retreat, Shelter };

struct FLandDisturbance
{
	TWeakObjectPtr<AActor> Actor;
	FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector;
	float Radius = 150.f;
	bool bVirtual = false;
};

struct FLandKind
{
	const ULandSpecies* Species = nullptr;
	const ULandMovementProfile* Move = nullptr;
	const ULandBehaviourProfile* Mind = nullptr;
	const ULandHabitatDefinition* Home = nullptr;
	FVector2D Center = FVector2D::ZeroVector;
	float Radius = 500.f;
	FName Label;
	TArray<int32> Shelters;
};

struct FLandAnimal
{
	FVector Pos = FVector::ZeroVector;
	FVector Target = FVector::ZeroVector;
	FVector Shelter = FVector::ZeroVector;
	float Yaw = 0.f, Face = 0.f, Speed = 0.f, WantSpeed = 0.f;
	float Size = 32.f, Seed = 0.f, Phase = 0.f, Gait = 0.f, Forage = 0.f, Look = 0.f;
	float StateTime = 0.f, StateLimit = 2.f, ThinkClock = 0.f;
	float Fear = 0.f, Alarm = -1.f, RetreatTime = 0.f, Ignore = 0.f;
	float Nerve = 1.f;
	int32 Kind = 0, Batch = 0, Slot = 0, ShelterIndex = INDEX_NONE;
	ELandState State = ELandState::Wander;
	bool bThreat = false;
	FVector Threat = FVector::ZeroVector;
};

struct FLandBatch
{
	TArray<FTransform> Transforms;
	TArray<float> Data;
};

USTRUCT(BlueprintType)
struct FLandAnimalInfo
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") int32 Index = -1;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") FName Placement;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") ELandState State = ELandState::Wander;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") FVector Location = FVector::ZeroVector;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") float Yaw = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") float Speed = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") float Fear = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") bool bSheltering = false;
};

USTRUCT(BlueprintType)
struct FLandStats
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") int32 Animals = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") int32 Batches = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") int32 Disturbances = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") int32 Shelters = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") int32 WalkableCells = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") int32 ActiveBrains = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") float DecisionsPerSecond = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") float SimulationMs = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") float UploadMs = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") int32 Retreating = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") int32 Sheltering = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") int32 Foraging = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") float WaterLevel = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Land Wildlife") float Time = 0.f;
};

/** Simulates and draws one land population. Place one per region. */
UCLASS()
class LANDWILDLIFE_API ALandWildlifeManager : public AActor
{
	GENERATED_BODY()
public:
	ALandWildlifeManager();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Land Wildlife") TObjectPtr<ULandPopulation> Population;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Land Wildlife") bool bUseNativeWater = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Land Wildlife|Disturbance") bool bAvoidBuoyantActors = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Land Wildlife|Disturbance") FName DisturbanceTag = TEXT("LandDisturbance");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Land Wildlife|Disturbance") float MinDisturbanceSpeed = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Land Wildlife|Cost") float DecisionRate = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Land Wildlife|Cost") float SleepDistance = 9000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Land Wildlife|Cost") float CellSize = 50.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Land Wildlife|Review") bool bDrawDebug = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Land Wildlife|Review") bool bDebugMeshes = false;

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UFUNCTION(BlueprintCallable, Category = "Land Wildlife") void Rebuild(float PopulationScale = 1.f);
	UFUNCTION(BlueprintCallable, Category = "Land Wildlife") void AddDisturbance(AActor* Actor, float Radius = 150.f);
	UFUNCTION(BlueprintCallable, Category = "Land Wildlife") void RemoveDisturbance(AActor* Actor);
	UFUNCTION(BlueprintPure, Category = "Land Wildlife") FLandStats GetStats() const;
	UFUNCTION(BlueprintPure, Category = "Land Wildlife") FLandAnimalInfo GetAnimal(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Land Wildlife") int32 GetAnimalCount() const { return Animals.Num(); }
	UFUNCTION(BlueprintPure, Category = "Land Wildlife") float GetGroundHeight(FVector Location) const;
	UFUNCTION(BlueprintPure, Category = "Land Wildlife") bool IsWalkable(FVector Location) const;

	UFUNCTION(BlueprintCallable, Category = "Land Wildlife|Review") void SetPaused(bool bInPaused) { bPaused = bInPaused; }
	UFUNCTION(BlueprintCallable, Category = "Land Wildlife|Review") void SetDrawDebug(bool bEnabled) { bDrawDebug = bEnabled; }
	UFUNCTION(BlueprintCallable, Category = "Land Wildlife|Review") void SetDebugMeshes(bool bEnabled);
	UFUNCTION(BlueprintCallable, Category = "Land Wildlife|Review") void Advance(float Seconds);
	UFUNCTION(BlueprintCallable, Category = "Land Wildlife|Review") void SetVirtualDisturbance(bool bEnabled, FVector Location, FVector Velocity);
	UFUNCTION(BlueprintCallable, Category = "Land Wildlife|Review") void DriveActor(AActor* Actor, FVector From, FVector To, float Speed);
	UFUNCTION(BlueprintCallable, Category = "Land Wildlife|Review") void ReleaseActor();
	UFUNCTION(BlueprintPure, Category = "Land Wildlife|Review") static FVector GetFrameCosts();

private:
	bool Prepare();
	void Clear();
	const ULandHabitatDefinition* HabitatOf(const FLandPlacement& P) const;
	void BakeHabitat();
	void CollectShelters();
	float HabitatScore(const FLandKind& K, const FVector& P) const;
	int32 Cell(const FVector& P) const;
	FVector CellCenter(int32 C) const;
	bool WalkableCell(int32 C) const;
	bool NearestWalkable(const FLandKind& K, FVector& P, float Reach) const;
	bool PickWander(FLandAnimal& A);
	bool PickShelter(FLandAnimal& A);
	float GroundZ(const FVector& P) const;
	float Rand(const FVector2D& R) { return Rng.FRandRange(R.X, FMath::Max(R.X, R.Y)); }

	void Step(float Dt);
	void UpdateDisturbances(float Dt);
	void MoveDriven(float Dt);
	void Sense(FLandAnimal& A, float Dt);
	void Think(FLandAnimal& A);
	void Enter(FLandAnimal& A, ELandState State, float Limit);
	void Walk(FLandAnimal& A, float Dt);
	void Upload();
	void DrawDebug() const;
	bool Asleep(int32 Kind) const { return Sleeping.IsValidIndex(Kind) && Sleeping[Kind]; }

	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Components;

	TArray<float> Height;
	TArray<float> SlopeZ;
	TArray<uint8> Walkable;
	TArray<FLandShelter> Shelters;
	TArray<FLandKind> Kinds;
	TArray<FLandAnimal> Animals;
	TArray<FLandBatch> Batches;
	TArray<FLandDisturbance> Threats;
	TArray<bool> Sleeping;
	FRandomStream Rng;
	FLandStats Stats;
	FVector2D Origin = FVector2D::ZeroVector;
	int32 SizeX = 0, SizeY = 0;
	float Water = 0.f, Clock = 0.f, SleepClock = 0.f, DecisionWindow = 0.f;
	int32 Decisions = 0;
	bool bPaused = false, bTesting = false;

	TWeakObjectPtr<AActor> Driven;
	FVector DriveTo, DriveVel, DriveHome;
	FRotator DriveHomeRot;
};
