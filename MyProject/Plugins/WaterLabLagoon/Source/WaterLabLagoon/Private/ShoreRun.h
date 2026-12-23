#pragma once

#include "CoreMinimal.h"
#include "LabWaveSurface.h"

class ALivingShore;

/** Reads shoreline queries after the living shore publishes. Does not animate materials. */
struct FShoreRun
{
    void Start(ALivingShore& Shore, const FString& InMode);
    void Step(ALivingShore& Shore);

private:
    void Prepare(ALivingShore& Shore);
    void Record(ALivingShore& Shore, const TCHAR* Case);
    void Film(ALivingShore& Shore);
    void CaptureCases(ALivingShore& Shore);
    void Finish(bool bSuccess);

    FString Mode, Folder, Csv;
    FLabWaveProfile Original;
    int32 Scenario = 0;
    int32 Frame = 0;
    bool bFailed = false;
    double Previous = 0;
    TArray<double> Wall, GPU;
};
