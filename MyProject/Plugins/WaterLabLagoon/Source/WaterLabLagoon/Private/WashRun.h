#pragma once

#include "CoreMinimal.h"
#include "LabWaveSurface.h"

class AShallowWash;

/** Reads wash queries after the shallow wash publishes. Does not animate materials. */
struct FWashRun
{
    void Start(AShallowWash& Wash, const FString& InMode);
    void Step(AShallowWash& Wash);

private:
    void Prepare(AShallowWash& Wash);
    void Record(AShallowWash& Wash, const TCHAR* Case);
    void Film(AShallowWash& Wash);
    void CaptureCases(AShallowWash& Wash);
    void CaptureRetreat(AShallowWash& Wash);
    void Finish(bool bSuccess);

    FString Mode, Folder, Csv;
    FLabWaveProfile Original;
    int32 Scenario = 0;
    int32 Frame = 0;
    bool bFailed = false;
    double Previous = 0;
    TArray<double> Wall, GPU;
};
