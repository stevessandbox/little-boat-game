#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "NearshoreWash.generated.h"

class AWaterBodyOcean;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMeshComponent;
class UTexture2D;
class UWaterBodyComponent;

/**
 * Lightweight beach-wash representation driven by the native Gerstner ocean.
 * Not a fluid solver and not a second wave clock.
 */
UCLASS()
class NATIVEWATERLAB_API ANearshoreWash : public AActor
{
	GENERATED_BODY()

public:
	ANearshoreWash();
	virtual void BeginDestroy() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool ShouldTickIfViewportsOnly() const override { return true; }

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Wash")
	TObjectPtr<UMaterialInterface> SheetMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Wash")
	TObjectPtr<UMaterialInterface> SandMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wash")
	float SheetAmount = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wash")
	float WetAmount = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wash")
	float DebugMode = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wash")
	float ShoreYCm = -3600.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wash")
	float BeachSlope = 0.065f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wash")
	float RunupGain = 1.85f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wash")
	float AdvanceCmPerSec = 280.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wash")
	float DrainCmPerSec = 110.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wash")
	float DryTauSeconds = 5.5f;

	/** Hold the current front so optics can be reviewed without changing the movement model. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Wash")
	bool bFreezeWash = false;

	UPROPERTY(VisibleInstanceOnly, Transient, Category="Wash")
	int32 BoundMeshes = 0;

	UPROPERTY(VisibleInstanceOnly, Transient, Category="Wash")
	float WashUpdateMs = 0.f;

	UPROPERTY(VisibleInstanceOnly, Transient, Category="Wash")
	float WaterTimeSeconds = 0.f;

	UPROPERTY(VisibleInstanceOnly, Transient, Category="Wash")
	float MeanFrontYCm = 0.f;

	UPROPERTY(VisibleInstanceOnly, Transient, Category="Wash")
	float MeanLineYCm = 0.f;

	UPROPERTY(VisibleInstanceOnly, Transient, Category="Wash")
	float DominantWaveHeightCm = 0.f;

	UPROPERTY(VisibleInstanceOnly, Transient, Category="Wash")
	FVector2D DominantDirection = FVector2D(0.f, 1.f);

	UFUNCTION(BlueprintCallable, Category="Wash")
	void ResetWash();

	UFUNCTION(BlueprintCallable, Category="Wash")
	void StepWash(float DeltaSeconds);

	/** Capture/tool reconstruction from t=0. Not used by the live StepWash path. */
	UFUNCTION(BlueprintCallable, Category="Wash")
	void ResimulateToTime(float TargetTimeSeconds);

	UFUNCTION(BlueprintCallable, Category="Wash")
	void SetDebugMode(float Mode);

	UFUNCTION(BlueprintCallable, Category="Wash")
	void SetSheetAmount(float Amount);

	UFUNCTION(BlueprintCallable, Category="Wash")
	void DumpProfile();

	UFUNCTION(BlueprintCallable, Category="Wash")
	void SetFreezeWash(bool bFreeze);

private:
	void BindMaterials();
	void EnsureResources();
	void FindOcean();
	void CacheWaveSummary();
	void PublishMaterials();
	void Integrate(float DeltaSeconds, float SampleTime);
	void RecoverToTime(float SampleTime);
	void DecayWetnessForSkippedTime(float SkippedSeconds);
	void UploadState();
	float TerrainHeightCm(float XCm, float YCm) const;
	float OceanSurfaceZCm(float XCm, float YCm, float TimeSeconds) const;
	float InstantWaterlineYCm(float XCm, float TimeSeconds, float HintYCm) const;
	float SampleWaveHeightCm(float XCm, float YCm, float TimeSeconds) const;
	float SampleWaveSpeedCm(float XCm, float YCm, float TimeSeconds) const;
	void Smooth(TArray<float>& Values, int32 Radius) const;

	UPROPERTY(Transient, DuplicateTransient)
	TObjectPtr<UMaterialInstanceDynamic> SheetMID;

	UPROPERTY(Transient, DuplicateTransient)
	TObjectPtr<UMaterialInstanceDynamic> SandMID;

	UPROPERTY(Transient, DuplicateTransient)
	TObjectPtr<UStaticMeshComponent> SheetMesh;

	UPROPERTY(Transient, DuplicateTransient)
	TObjectPtr<UTexture2D> StateTexture;

	TWeakObjectPtr<AWaterBodyOcean> OceanActor;
	TWeakObjectPtr<UWaterBodyComponent> OceanBody;

	int32 Width = 0;
	int32 Height = 0;
	TArray<float> LineYCm;
	TArray<float> FrontYCm;
	TArray<float> PrevFrontYCm;
	TArray<float> Wetness;
	TArray<FFloat16Color> Pixels;
	float LastSampleTime = -1.f;
	bool bHasState = false;
	bool bHasStepped = false;
	bool bTextureRooted = false;
};
