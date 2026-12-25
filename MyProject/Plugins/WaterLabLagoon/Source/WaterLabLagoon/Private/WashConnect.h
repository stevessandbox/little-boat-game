#pragma once

#include "CoreMinimal.h"
#include "Async/Future.h"

class ALagoonSurface;
class UMaterialInstanceDynamic;
class UTexture2D;

/** World-space lagoon connectivity for the wash. Not a fluid solver. */
struct FWashConnect
{
    ~FWashConnect();

    void EnsureResources();
    void Update(ALagoonSurface& Water, UMaterialInstanceDynamic& Dest, float DeltaSeconds, bool bEnabled);
    void Bind(UMaterialInstanceDynamic& Dest, bool bEnabled) const;

    UTexture2D* Texture = nullptr;
    float LastUpdateMs = 0.f;
    int32 Width = 0;
    int32 Height = 0;

private:
    void BuildLagoon();
    void FloodMask(const TArray<uint8>& Walkable, TArray<uint8>& OutMask, TArray<int32>& OutDist);
    void FloodConnected();
    void OpenEnclosedHoles();
    void CloseNearPockets();
    void DilateHoles(int32 Radius);
    void UploadDisplay(const TArray<uint8>& Source);
    void PublishDisplay(UMaterialInstanceDynamic& Dest, float StepSeconds, bool bEnabled);
    void WaitForDrain();

    TArray<float> Cover;
    TArray<float> Depth;
    TArray<float> Speed;
    TArray<float> Film;
    TArray<float> Sheet;
    TArray<uint8> Lagoon;
    TArray<uint8> Connected;
    TArray<uint8> Blocked;
    TArray<int32> Dist;
    TArray<int32> HoleId;
    TArray<uint8> OpenDry;
    TArray<uint8> Blur;
    TArray<uint8> Display;
    TArray<float> JobCover;
    TArray<float> JobDepth;
    TArray<float> JobFilm;
    TArray<uint8> JobLagoon;
    TArray<uint8> JobConnected;
    TFuture<void> DrainFuture;
    bool bHasDisplay = false;
    bool bTextureRooted = false;
    bool bDrainInFlight = false;
    float PendingSeconds = 0.f;
    float JobStepSeconds = 0.f;
    double JobStartSeconds = 0.0;
};
