#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "RegionalWaterRampEditorLibrary.generated.h"

class ARegionalWaterRampLake;
class UMaterial;
class UMaterialFunction;
class UWaterWavesAsset;

/** Editor-only setup helpers for the Regional Water Ramp prototype. */
UCLASS()
class URegionalWaterRampEditorLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Fills an empty material function with the shared smoothstep ramp. */
	UFUNCTION(BlueprintCallable, Category = "Regional Water")
	static FString BuildRampFunction(UMaterialFunction* Function);

	/** Inserts the ramp directly after ComputeGerstnerWaves in a project-owned material copy. */
	UFUNCTION(BlueprintCallable, Category = "Regional Water")
	static FString InsertRamp(UMaterial* Material, UMaterialFunction* RampFunction);

	/** Spawns the ramp lake through the stock lake factory so it receives the native defaults. */
	UFUNCTION(BlueprintCallable, Category = "Regional Water")
	static ARegionalWaterRampLake* SpawnRampLake(UWaterWavesAsset* Waves);
};
