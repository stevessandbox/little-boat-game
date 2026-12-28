#pragma once

#include "CoreMinimal.h"
#include "WaterBodyLakeActor.h"
#include "WaterBodyLakeComponent.h"
#include "RegionalWaterRampLake.generated.h"

/** One native wave-inclusive water query plus the spatial multiplier applied to it. */
USTRUCT(BlueprintType)
struct FRegionalWaterSample
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Regional Water")
	bool bValid = false;

	UPROPERTY(BlueprintReadOnly, Category = "Regional Water")
	FVector QueryLocation = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "Regional Water")
	float SpatialMultiplier = 1.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Regional Water")
	float DepthAttenuation = 1.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Regional Water")
	float TotalAttenuation = 1.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Regional Water")
	float PlaneHeight = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Regional Water")
	float SurfaceHeight = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Regional Water")
	float WaveHeight = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Regional Water")
	float Depth = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Regional Water")
	float WaveTime = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Regional Water")
	FVector SurfaceNormal = FVector::UpVector;
};

/**
 * Native lake component whose wave attenuation is scaled by a static smoothstep ramp along world X.
 * The same ramp parameters are pushed to the water material instances.
 */
UCLASS(Blueprintable)
class REGIONALWATERRAMP_API URegionalWaterRampLakeComponent : public UWaterBodyLakeComponent
{
	GENERATED_BODY()

public:
	URegionalWaterRampLakeComponent(const FObjectInitializer& ObjectInitializer);

	static const FName StartParam;
	static const FName WidthParam;
	static const FName LowParam;
	static const FName HighParam;

	/** World X where the transition begins. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Regional Water")
	float RampStartX = -2500.0f;

	/** Length of the transition along world X. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Regional Water", meta = (ClampMin = "1.0"))
	float RampWidth = 5000.0f;

	/** Multiplier before the transition. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Regional Water", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float LowMultiplier = 0.25f;

	/** Multiplier after the transition. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Regional Water", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float HighMultiplier = 1.0f;

	UFUNCTION(BlueprintPure, Category = "Regional Water")
	float GetSpatialMultiplier(const FVector& WorldLocation) const;

	UFUNCTION(BlueprintCallable, Category = "Regional Water")
	FRegionalWaterSample SampleWater(const FVector& WorldLocation) const;

	/** Returns the average microseconds spent per native wave-inclusive query. */
	UFUNCTION(BlueprintCallable, Category = "Regional Water")
	float BenchmarkQueries(int32 Count) const;

	virtual bool SetDynamicParametersOnMID(UMaterialInstanceDynamic* InMID) override;

protected:
	virtual float GetWaveAttenuationFactor(const FVector& InPosition, float InWaterDepth) const override;

#if WITH_EDITOR
	virtual void PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent) override;
#endif

private:
	float SafeWidth() const { return FMath::Max(RampWidth, 1.0f); }
	float SafeLow() const { return FMath::Clamp(LowMultiplier, 0.0f, 1.0f); }
	float SafeHigh() const { return FMath::Clamp(HighMultiplier, 0.0f, 1.0f); }
};

/** Lake actor that creates URegionalWaterRampLakeComponent. */
UCLASS(Blueprintable)
class REGIONALWATERRAMP_API ARegionalWaterRampLake : public AWaterBodyLake
{
	GENERATED_BODY()

public:
	ARegionalWaterRampLake(const FObjectInitializer& ObjectInitializer);
};
