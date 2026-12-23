#pragma once

#include "CoreMinimal.h"

class ALagoonSurface;

/** Opt-in standalone comparison driver. Never created in ordinary play. */
struct FLagoonRun
{
    FString Mode, Folder;
    int32 Frame = -1;
    double Deadline = 0, Previous = 0;
    TArray<double> Wall, GPU;
    bool bFailed = false;

    void Start(ALagoonSurface& Water, const FString& InMode);
    void Step(ALagoonSurface& Water);
    bool Depth(ALagoonSurface& Water, bool bWarmup);
    bool QueryChecks(ALagoonSurface& Water);
    void View(ALagoonSurface& Water, FName Tag);
};
