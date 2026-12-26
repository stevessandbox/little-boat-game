#include "LagoonWaterWaves.h"

#include "EngineUtils.h"
#include "LagoonSurface.h"

ALagoonSurface* ULagoonWaterWaves::ResolveLagoon() const
{
    if (IsValid(Lagoon))
    {
        return Lagoon;
    }
    if (const UWorld* World = GetWorld())
    {
        for (TActorIterator<ALagoonSurface> It(World); It; ++It)
        {
            return *It;
        }
    }
    return nullptr;
}

float ULagoonWaterWaves::GetWaveHeightAtPosition(const FVector& InPosition, float InWaterDepth, float InTime, FVector& OutNormal) const
{
    OutNormal = FVector::UpVector;
    ALagoonSurface* Surface = ResolveLagoon();
    FLabSurfaceSample Sample;
    if (!Surface || !Surface->SampleWaterSurface(InPosition, Sample))
    {
        return 0.f;
    }
    OutNormal = Sample.Normal;
    // Native queries add this offset to the water-plane Z. SampleWaterSurface
    // already returns the inverse-mapped world height of the visible lagoon.
    return float(Sample.HeightCm - InPosition.Z);
}

float ULagoonWaterWaves::GetSimpleWaveHeightAtPosition(const FVector& InPosition, float InWaterDepth, float InTime) const
{
    FVector Normal;
    return GetWaveHeightAtPosition(InPosition, InWaterDepth, InTime, Normal);
}

float ULagoonWaterWaves::GetWaveAttenuationFactor(const FVector& InPosition, float InWaterDepth, float InTargetWaveMaskDepth) const
{
    // The custom lagoon does not use Unreal's depth-mask fade. Returning the
    // native attenuation would flatten the queried surface near the default
    // 150 cm spline depth.
    return 1.f;
}
