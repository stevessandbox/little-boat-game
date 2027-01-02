#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShoreBirdTypes.h"
#include "ShoreBirdManager.generated.h"

struct FBirdDisturbance
{
	TWeakObjectPtr<AActor> Actor;
	FVector Pos = FVector::ZeroVector;
	FVector Vel = FVector::ZeroVector;
	float Radius = 160.f;
	bool bVirtual = false;
};

struct FBirdHome
{
	FName Label;
	FVector Center = FVector::ZeroVector;
	float Radius = 420.f;
	bool bPreferPerch = true;
};

struct FBird
{
	FVector Pos = FVector::ZeroVector;
	FVector Target = FVector::ZeroVector;
	FVector FlightStart = FVector::ZeroVector;
	FVector FlightEnd = FVector::ZeroVector;
	FVector Threat = FVector::ZeroVector;
	float Yaw = 0.f;
	float Face = 0.f;
	float Speed = 0.f;
	float Size = 22.f;
	float Seed = 0.f;
	float Nerve = 1.f;
	float Delay = 0.22f;
	float Alarm = -1.f;
	float StateTime = 0.f;
	float StateLimit = 2.f;
	float ThinkClock = 0.f;
	float FlightT = 0.f;
	float FlightDur = 1.4f;
	float FlightPeak = 180.f;
	float HopPhase = 0.f;
	int32 Home = 0;
	int32 Perch = INDEX_NONE;
	int32 LandPerch = INDEX_NONE;
	EBirdState State = EBirdState::GroundIdle;
	EBirdState Rest = EBirdState::GroundIdle;
	bool bThreat = false;
	bool bPreferPerch = true;
};

USTRUCT(BlueprintType)
struct FBirdInfo
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 Index = -1;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") FName Placement;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") EBirdState State = EBirdState::GroundIdle;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") FVector Location = FVector::ZeroVector;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") float Yaw = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") float Speed = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") float Size = 22.f;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") float Nerve = 1.f;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 Perch = -1;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") bool bAirborne = false;
};

USTRUCT(BlueprintType)
struct FBirdStats
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 Birds = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 Perches = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 WalkableCells = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 Disturbances = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 Airborne = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 Perched = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 Hopping = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 Alerts = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 Flights = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") int32 RejectedFlights = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") float SimulationMs = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") float WaterLevel = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Shore Bird") float Time = 0.f;
};

/** Simulates one shore-bird flock. Presentation uses skeletal followers. */
UCLASS()
class SHOREBIRD_API AShoreBirdManager : public AActor
{
	GENERATED_BODY()
public:
	AShoreBirdManager();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird") TObjectPtr<UBirdPopulation> Population;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird") bool bUseNativeWater = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird|Disturbance") FName DisturbanceTag = TEXT("LandDisturbance");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird|Disturbance") float MinDisturbanceSpeed = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird|Disturbance") float Awareness = 980.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird|Disturbance") float ContagionRadius = 520.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird|Flight") float MinFlight = 420.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird|Flight") float MaxFlight = 1180.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird|Flight") float FlightSpeed = 620.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird|Cost") float DecisionRate = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird|Cost") float SleepDistance = 9000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird|Cost") float CellSize = 50.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shore Bird|Review") bool bDrawDebug = false;

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UFUNCTION(BlueprintCallable, Category = "Shore Bird") void Rebuild();
	UFUNCTION(BlueprintPure, Category = "Shore Bird") FBirdStats GetStats() const;
	UFUNCTION(BlueprintPure, Category = "Shore Bird") FBirdInfo GetBird(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Shore Bird") int32 GetBirdCount() const { return Birds.Num(); }
	UFUNCTION(BlueprintPure, Category = "Shore Bird") int32 GetPerchCount() const { return Perches.Num(); }
	UFUNCTION(BlueprintPure, Category = "Shore Bird") FBirdPerch GetPerch(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Shore Bird") float GetGroundHeight(FVector Location) const;
	UFUNCTION(BlueprintPure, Category = "Shore Bird") bool IsWalkable(FVector Location) const;
	UFUNCTION(BlueprintCallable, Category = "Shore Bird|Review") void SetPaused(bool bInPaused) { bPaused = bInPaused; }
	UFUNCTION(BlueprintCallable, Category = "Shore Bird|Review") void SetDrawDebug(bool bEnabled) { bDrawDebug = bEnabled; }
	UFUNCTION(BlueprintCallable, Category = "Shore Bird|Review") void Advance(float Seconds);
	UFUNCTION(BlueprintCallable, Category = "Shore Bird|Review") void SetVirtualDisturbance(bool bEnabled, FVector Location, FVector Velocity);
	UFUNCTION(BlueprintPure, Category = "Shore Bird|Review") static FVector GetFrameCosts();

private:
	bool Prepare();
	void Clear();
	void BakeGround();
	void BakePerches();
	void SpawnBirds();
	int32 Cell(const FVector& P) const;
	FVector CellCenter(int32 C) const;
	bool WalkableCell(int32 C) const;
	bool HeightSampleValid(int32 X, int32 Y) const;
	float GroundZ(const FVector& P) const;
	bool NearestWalkable(const FBirdHome& Home, FVector& P, float Reach) const;
	int32 FindPerch(const FVector& Near, float Reach, int32 IgnoreBird, bool bPreferFree) const;
	bool PerchFree(int32 PerchIndex, int32 IgnoreBird) const;
	bool PickHop(FBird& B);
	bool PickFlight(FBird& B, bool bFlee);
	bool ValidateFlight(const FVector& Start, const FVector& End, float Peak) const;
	FVector FlightPoint(const FBird& B, float T) const;
	float Rand(float A, float B) { return Rng.FRandRange(A, FMath::Max(A, B)); }

	void Step(float Dt);
	void CollectDisturbances();
	void UpdateDisturbances(float Dt);
	void Sense(FBird& B, int32 Index, float Dt);
	void Think(FBird& B, int32 Index);
	void Enter(FBird& B, EBirdState State, float Limit);
	void Move(FBird& B, float Dt);
	void DrawDebug() const;
	bool Asleep() const { return bSleeping; }

	TArray<float> Height;
	TArray<float> SlopeZ;
	TArray<uint8> Walkable;
	TArray<FBirdPerch> Perches;
	TArray<FBirdHome> Homes;
	TArray<FBird> Birds;
	TArray<FBirdDisturbance> Threats;
	FRandomStream Rng;
	FBirdStats Stats;
	FVector2D Origin = FVector2D::ZeroVector;
	int32 SizeX = 0, SizeY = 0;
	float Water = 0.f, Clock = 0.f, SleepClock = 0.f;
	bool bPaused = false, bSleeping = false;
};
