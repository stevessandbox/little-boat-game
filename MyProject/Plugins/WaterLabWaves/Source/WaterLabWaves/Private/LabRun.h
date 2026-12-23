#pragma once

#include "CoreMinimal.h"

class ALabWaveSurface;

/** Opt-in, offline diagnostics. Never allocated in a normal game or editor viewport. */
struct FLabRun
{
    FString Mode;
    FString Folder;
    int32 Frame = -1;
    double LoadDeadline = 0;
    double LastFrame = 0;
    TArray<double> FrameMs;
    TArray<double> GpuMs;
    bool bFailed = false;

    void Start(ALabWaveSurface& Actor);
    void Step(ALabWaveSurface& Actor);
    bool CheckDepth(ALabWaveSurface& Actor, bool bWarmup = false);
};
