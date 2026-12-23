#pragma once

#include "CoreMinimal.h"
#include "LabWaveSurface.h"

class AFloatingBoat;

/** Reads post-response transforms. Only the input wave field and camera are driven. */
struct FBoatRun
{
    void Start(AFloatingBoat& Boat, const FString& InMode);
    void Step(AFloatingBoat& Boat);

private:
    void Prepare(AFloatingBoat& Boat);
    void Record(AFloatingBoat& Boat, const TCHAR* Case);
    void Film(AFloatingBoat& Boat);
    void Finish(bool bSuccess);

    FString Mode, Folder, Csv;
    FLabWaveProfile Original;
    int32 Scenario = 0;
    int32 Frame = 0;
    bool bFailed = false;
};
