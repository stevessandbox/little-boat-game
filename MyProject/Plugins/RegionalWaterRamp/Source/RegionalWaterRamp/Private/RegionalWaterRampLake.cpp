#include "RegionalWaterRampLake.h"

#include "HAL/PlatformTime.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, RegionalWaterRamp)

const FName URegionalWaterRampLakeComponent::StartParam(TEXT("RegionalRampStart"));
const FName URegionalWaterRampLakeComponent::WidthParam(TEXT("RegionalRampWidth"));
const FName URegionalWaterRampLakeComponent::LowParam(TEXT("RegionalRampLow"));
const FName URegionalWaterRampLakeComponent::HighParam(TEXT("RegionalRampHigh"));

namespace
{
	// Same flags the game-thread UBuoyancyComponent path uses.
	const EWaterBodyQueryFlags BuoyancyQueryFlags =
		EWaterBodyQueryFlags::ComputeLocation
		| EWaterBodyQueryFlags::ComputeNormal
		| EWaterBodyQueryFlags::ComputeImmersionDepth
		| EWaterBodyQueryFlags::ComputeVelocity
		| EWaterBodyQueryFlags::IncludeWaves;
}

URegionalWaterRampLakeComponent::URegionalWaterRampLakeComponent(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
}

float URegionalWaterRampLakeComponent::GetSpatialMultiplier(const FVector& WorldLocation) const
{
	const float T = FMath::Clamp((static_cast<float>(WorldLocation.X) - RampStartX) / SafeWidth(), 0.0f, 1.0f);
	const float S = T * T * (3.0f - 2.0f * T);
	return FMath::Lerp(SafeLow(), SafeHigh(), S);
}

float URegionalWaterRampLakeComponent::GetWaveAttenuationFactor(const FVector& InPosition, float InWaterDepth) const
{
	return Super::GetWaveAttenuationFactor(InPosition, InWaterDepth) * GetSpatialMultiplier(InPosition);
}

bool URegionalWaterRampLakeComponent::SetDynamicParametersOnMID(UMaterialInstanceDynamic* InMID)
{
	if (!Super::SetDynamicParametersOnMID(InMID))
	{
		return false;
	}
	InMID->SetScalarParameterValue(StartParam, RampStartX);
	InMID->SetScalarParameterValue(WidthParam, SafeWidth());
	InMID->SetScalarParameterValue(LowParam, SafeLow());
	InMID->SetScalarParameterValue(HighParam, SafeHigh());
	return true;
}

FRegionalWaterSample URegionalWaterRampLakeComponent::SampleWater(const FVector& WorldLocation) const
{
	FRegionalWaterSample Sample;
	Sample.QueryLocation = WorldLocation;
	Sample.SpatialMultiplier = GetSpatialMultiplier(WorldLocation);

	const TValueOrError<FWaterBodyQueryResult, EWaterBodyQueryError> Result =
		TryQueryWaterInfoClosestToWorldLocation(WorldLocation, BuoyancyQueryFlags);
	if (!Result.HasValue())
	{
		return Sample;
	}

	const FWaterBodyQueryResult& Query = Result.GetValue();
	const FWaveInfo& Wave = Query.GetWaveInfo();
	Sample.bValid = true;
	Sample.QueryLocation = Query.GetWaterPlaneLocation();
	Sample.SpatialMultiplier = GetSpatialMultiplier(Sample.QueryLocation);
	Sample.PlaneHeight = Query.GetWaterPlaneLocation().Z;
	Sample.SurfaceHeight = Query.GetWaterSurfaceLocation().Z;
	Sample.WaveHeight = Wave.Height;
	Sample.TotalAttenuation = Wave.AttenuationFactor;
	Sample.WaveTime = Wave.ReferenceTime;
	Sample.SurfaceNormal = Query.GetWaterSurfaceNormal();
	if (EnumHasAnyFlags(Query.GetQueryFlags(), EWaterBodyQueryFlags::ComputeDepth))
	{
		Sample.Depth = Query.GetWaterPlaneDepth();
		if (HasWaves())
		{
			Sample.DepthAttenuation = Super::GetWaveAttenuationFactor(Sample.QueryLocation, Sample.Depth);
		}
	}
	return Sample;
}

float URegionalWaterRampLakeComponent::BenchmarkQueries(int32 Count) const
{
	Count = FMath::Max(Count, 1);
	double Sink = 0.0;
	const double Begin = FPlatformTime::Seconds();
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FVector Location(-8000.0 + (Index % 1600) * 10.0, -3000.0 + (Index % 600) * 10.0, 0.0);
		const TValueOrError<FWaterBodyQueryResult, EWaterBodyQueryError> Result =
			TryQueryWaterInfoClosestToWorldLocation(Location, BuoyancyQueryFlags);
		if (Result.HasValue())
		{
			Sink += Result.GetValue().GetWaterSurfaceLocation().Z;
		}
	}
	const double Elapsed = FPlatformTime::Seconds() - Begin;
	UE_LOG(LogTemp, Log, TEXT("RegionalWaterRamp benchmark sink %f"), Sink);
	return static_cast<float>(Elapsed * 1.0e6 / Count);
}

#if WITH_EDITOR
void URegionalWaterRampLakeComponent::PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent)
{
	Super::PostEditChangeProperty(PropertyChangedEvent);
	if (!IsTemplate() && GetWorld())
	{
		UpdateMaterialInstances();
	}
}
#endif

ARegionalWaterRampLake::ARegionalWaterRampLake(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	WaterBodyLakeComponentClass = URegionalWaterRampLakeComponent::StaticClass();
}
