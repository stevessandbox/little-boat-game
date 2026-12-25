#pragma once

#include "CoreMinimal.h"

class ALivingShore;

/** Isolated v07 terrain-contact captures. Does not change lagoon waves. */
struct FTerrainRun
{
    void Start(ALivingShore& Shore, const FString& InMode);
    void Step(ALivingShore& Shore);

private:
    void Capture(ALivingShore& Shore);
    void Bench(ALivingShore& Shore);
    void Finish(bool bSuccess);
    void ApplyHide(ALivingShore& Shore);

    FString Mode, Folder;
    int32 Frame = 0;
    bool bFailed = false;
    bool bHide = false;
    double Previous = 0;
    TArray<double> Wall, GPU;
};
