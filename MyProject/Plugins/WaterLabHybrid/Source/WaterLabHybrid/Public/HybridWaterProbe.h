#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HybridBuoyantActor.h"
#include "HybridWaterProbe.generated.h"

class ACameraActor;
class AHybridWaterProxy;
class ALagoonSurface;

/** Records custom vs native query heights and captures Play stills. */
UCLASS()
class WATERLABHYBRID_API AHybridWaterProbe : public AActor
{
    GENERATED_BODY()

public:
    AHybridWaterProbe();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;

    UPROPERTY(EditAnywhere, Category="Probe")
    TObjectPtr<ALagoonSurface> Lagoon;

    UPROPERTY(EditAnywhere, Category="Probe")
    TObjectPtr<AHybridWaterProxy> Proxy;

    UPROPERTY(EditAnywhere, Category="Probe")
    bool bShowDebug = true;

private:
    void ResolveActors();
    void SampleAndLog();
    void CaptureIfNeeded();
    void SwitchCamera(const TCHAR* Tag);
    void FrameSubject(const FVector& Target, float DistanceCm, float HeightCm);
    AHybridBuoyantActor* FindBody(EHybridFloatKind Kind, const FVector& Near) const;
    void WriteSummary() const;

    UPROPERTY()
    TObjectPtr<ACameraActor> FollowCamera;

    float Elapsed = 0.f;
    int32 CaptureIndex = 0;
    int32 QueryCount = 0;
    bool bCapturePending = false;
    int32 CaptureWaitFrames = 0;
    FString CsvPath;
    TArray<float> CaptureTimes;
    TArray<FString> CaptureCameras;
};
