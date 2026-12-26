#pragma once

#include "CoreMinimal.h"
#include "WaterWaves.h"
#include "LagoonWaterWaves.generated.h"

class ALagoonSurface;

/** Native Water wave object that returns the custom lagoon surface as a wave offset. */
UCLASS()
class WATERLABHYBRID_API ULagoonWaterWaves : public UWaterWaves
{
    GENERATED_BODY()

public:
    UPROPERTY(EditAnywhere, Category="Water")
    TObjectPtr<ALagoonSurface> Lagoon;

    UPROPERTY(EditAnywhere, Category="Water", meta=(ClampMin="1"))
    float MaxHeightCm = 80.f;

    virtual float GetMaxWaveHeight() const override { return MaxHeightCm; }
    virtual float GetWaveHeightAtPosition(const FVector& InPosition, float InWaterDepth, float InTime, FVector& OutNormal) const override;
    virtual float GetSimpleWaveHeightAtPosition(const FVector& InPosition, float InWaterDepth, float InTime) const override;
    virtual float GetWaveAttenuationFactor(const FVector& InPosition, float InWaterDepth, float InTargetWaveMaskDepth) const override;

    ALagoonSurface* ResolveLagoon() const;
};
