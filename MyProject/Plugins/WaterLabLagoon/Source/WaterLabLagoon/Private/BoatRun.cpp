#include "BoatRun.h"

#if !UE_BUILD_SHIPPING
#include "Camera/CameraActor.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FloatingBoat.h"
#include "GameFramework/PlayerController.h"
#include "LagoonSurface.h"
#include "Misc/FileHelper.h"
#include "MooredBuoyancyComponent.h"
#include "UnrealClient.h"

namespace
{
    struct FSea
    {
        const TCHAR* Name;
        float Amplitude, Rotate, Rate;
        int32 Hz;
    };

    // Rate scales wave frequency relative to the boat's response, not the video frame rate.
    const FSea Cases[] = {
        {TEXT("Flat"), 0, 0, 1, 60}, {TEXT("Lagoon"), 1, 0, 1, 60},
        {TEXT("Sheltered"), .4f, 35, .5f, 60}, {TEXT("Beam"), 1, 90, 1, 60},
        {TEXT("Fast"), 1.3f, -50, 1.5f, 60}, {TEXT("Hz30"), 1, 0, 1, 30},
        {TEXT("Hz120"), 1, 0, 1, 120}
    };
}

void FBoatRun::Start(AFloatingBoat& Boat, const FString& InMode)
{
    Mode = InMode;
    FString FolderName = TEXT("WaterLab_v04");
    FParse::Value(FCommandLine::Get(), TEXT("BoatRunDir="), FolderName);
    Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) / FolderName;
    IFileManager::Get().MakeDirectory(*Folder, true);
    ALagoonSurface* Water = Boat.Buoyancy->Water;
    if (!IsValid(Water) || (Mode != TEXT("Live") && Mode != TEXT("Film") && Mode != TEXT("Check")))
    {
        Finish(false);
        return;
    }
    Original = Water->Profile;
    Csv = TEXT("case,frame,time,x,y,yaw,z,pitch,roll,targetZ,targetPitch,targetRoll,meshError");
    for (int32 I = 0; I < Boat.Buoyancy->Stations.Num(); ++I)
    {
        Csv += FString::Printf(TEXT(",h%d"), I);
    }
    Csv += TEXT("\n");
    if (Mode != TEXT("Live"))
    {
        Water->bFreeze = true;
        Water->SimulationSeconds = 0;
        if (Mode == TEXT("Check"))
        {
            Prepare(Boat);
        }
    }
    UE_LOG(LogTemp, Display, TEXT("BoatRun %s: %s"), *Mode, *Folder);
}

void FBoatRun::Prepare(AFloatingBoat& Boat)
{
    const FSea& Sea = Cases[Scenario];
    ALagoonSurface& Water = *Boat.Buoyancy->Water;
    Water.Profile = Original;
    Water.AmplitudeScale = Sea.Amplitude;
    Water.SimulationSeconds = 0;
    for (FLabWave* Wave : {&Water.Profile.Swell, &Water.Profile.Secondary,
                           &Water.Profile.CrossWave, &Water.Profile.Chop})
    {
        Wave->DirectionDegrees += Sea.Rotate;
        Wave->PeriodSeconds /= Sea.Rate;
    }
    UE_LOG(LogTemp, Display, TEXT("BoatRun %s amplitude %.2f heading delta %.1f rate %.2f Hz %d"),
        Sea.Name, Sea.Amplitude, Sea.Rotate, Sea.Rate, Sea.Hz);
}

void FBoatRun::Record(AFloatingBoat& Boat, const TCHAR* Case)
{
    const UMooredBuoyancyComponent& B = *Boat.Buoyancy;
    const FVector P = Boat.GetActorLocation();
    const FRotator R = Boat.GetActorRotation();
    const double MeshError = FVector::Distance(P, Boat.Visual->GetComponentLocation());
    bFailed |= !B.bValidContact || P.ContainsNaN() || R.ContainsNaN()
        || !Boat.Visual->GetStaticMesh() || MeshError > .001
        || !Boat.Visual->GetComponentQuat().Equals(Boat.GetActorQuat(), 1.e-5);
    Csv += FString::Printf(TEXT("%s,%d,%.9f,%.7f,%.7f,%.7f,%.7f,%.7f,%.7f,%.7f,%.7f,%.7f,%.7f"),
        Case, Frame, B.Water->SimulationSeconds, P.X, P.Y, R.Yaw, P.Z, R.Pitch, R.Roll,
        B.TargetHeightCm, B.TargetRotation.Pitch, B.TargetRotation.Roll, MeshError);
    // Independently re-sample at the measured heading, for an offline plane fit.
    const FRotator Heading(0, R.Yaw, 0);
    for (const FHullStation& Station : B.Stations)
    {
        FLabSurfaceSample Sample;
        const FVector Local(Station.LocalCm.X, Station.LocalCm.Y, 0);
        bFailed |= !B.Water->SampleWaterSurface(P + Heading.RotateVector(Local * Boat.GetActorScale3D()), Sample);
        Csv += FString::Printf(TEXT(",%.7f"), Sample.HeightCm);
    }
    Csv += TEXT("\n");
}

void FBoatRun::Film(AFloatingBoat& Boat)
{
    static const TCHAR* Views[] = {TEXT("Crest"), TEXT("Low"), TEXT("Gameplay"), TEXT("Overhead")};
    const FString Name(Views[Scenario]);
    if (Frame == 0)
    {
        ACameraActor* Camera = nullptr;
        for (TActorIterator<ACameraActor> It(Boat.GetWorld()); It; ++It)
        {
            if (It->ActorHasTag(FName(*Name)))
            {
                Camera = *It;
                break;
            }
        }
        if (!Camera)
        {
            Finish(false);
            return;
        }
        Boat.GetWorld()->GetFirstPlayerController()->SetViewTarget(Camera);
    }
    // Identical 3 s pre-roll per view, then 6 s of motion. Do not animate the boat here.
    if (Frame >= 90 && Frame < 270 && (Scenario < 3 || Frame == 150))
    {
        const FString File = FString::Printf(TEXT("%s_%03d.png"), *Name, Frame - 90);
        FScreenshotRequest::RequestScreenshot(Folder / File, false, false);
    }
    Record(Boat, *Name);
    if (++Frame == (Scenario == 3 ? 152 : 271))
    {
        Frame = 0;
        if (++Scenario == UE_ARRAY_COUNT(Views))
        {
            Finish(!bFailed);
            return;
        }
    }
    Boat.Buoyancy->Water->SimulationSeconds = Frame / 30.;
}

void FBoatRun::Step(AFloatingBoat& Boat)
{
    if (!IsValid(Boat.Buoyancy->Water))
    {
        Finish(false);
        return;
    }
    if (Mode == TEXT("Film"))
    {
        Film(Boat);
        return;
    }
    if (Mode == TEXT("Live"))
    {
        Record(Boat, TEXT("Live"));
        if (++Frame >= 900 && Boat.Buoyancy->Water->SimulationSeconds >= 10.)
        {
            Finish(!bFailed);
        }
        return;
    }
    const FSea& Sea = Cases[Scenario];
    Record(Boat, Sea.Name);
    // Advance only after reading the actual moved actor; the next pre-physics
    // publication is consumed by both the material and the buoyancy component.
    ++Frame;
    if (Frame > 10 * Sea.Hz + 30)
    {
        Frame = 0;
        if (++Scenario == UE_ARRAY_COUNT(Cases))
        {
            Finish(!bFailed);
            return;
        }
        Prepare(Boat);
    }
    else
    {
        Boat.Buoyancy->Water->SimulationSeconds = FMath::Min(10., double(Frame) / Sea.Hz);
    }
}

void FBoatRun::Finish(bool bSuccess)
{
    bSuccess &= FFileHelper::SaveStringToFile(Csv, *(Folder / (Mode + TEXT(".csv"))),
                                               FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    UE_LOG(LogTemp, Display, TEXT("BoatRun %s result %s"), *Mode, bSuccess ? TEXT("PASS") : TEXT("FAIL"));
    FPlatformMisc::RequestExitWithStatus(false, bSuccess ? 0 : 1);
}
#endif
