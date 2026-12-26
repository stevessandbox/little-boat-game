#include "LivingShore.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "LagoonSurface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Parse.h"
#include "ShoreRun.h"
#include "TerrainRun.h"

ALivingShore::ALivingShore()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PostPhysics;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("ShoreRoot")));
}

void ALivingShore::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    if (!IsRunningCommandlet())
    {
        BindMaterials();
        Publish();
    }
}

void ALivingShore::BeginPlay()
{
    Super::BeginPlay();
    if (IsValid(Water))
    {
        AddTickPrerequisiteActor(Water);
    }
    BindMaterials();
    Publish();
#if !UE_BUILD_SHIPPING
    FString Mode;
    if (FParse::Value(FCommandLine::Get(), TEXT("ShoreRun="), Mode))
    {
        Run = MakeShared<FShoreRun>();
        Run->Start(*this, Mode);
    }
    FString TerrainMode;
    const FString MapPath = GetWorld() ? GetWorld()->GetOutermost()->GetName() : FString();
    if ((MapPath.Contains(TEXT("WaterLab_v07Terrain")) || MapPath.Contains(TEXT("WaterLab_v08LivingCoast")))
        && FParse::Value(FCommandLine::Get(), TEXT("TerrainRun="), TerrainMode))
    {
        TerrainRun = MakeShared<FTerrainRun>();
        TerrainRun->Start(*this, TerrainMode);
    }
#endif
}

void ALivingShore::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    Publish();
    if (bShowWaterline)
    {
        DrawWaterline();
    }
#if !UE_BUILD_SHIPPING
    if (Run)
    {
        Run->Step(*this);
    }
    if (TerrainRun)
    {
        TerrainRun->Step(*this);
    }
#endif
}

void ALivingShore::BindMaterials()
{
    ShoreMIDs.Reset();
    BoundMeshes = 0;
    UWorld* World = GetWorld();
    if (!World || (!ShoreMaterial && !RockMaterial))
    {
        return;
    }
    for (TActorIterator<AActor> It(World); It; ++It)
    {
        TArray<UStaticMeshComponent*> Meshes;
        It->GetComponents<UStaticMeshComponent>(Meshes);
        for (UStaticMeshComponent* Mesh : Meshes)
        {
            UMaterialInterface* Current = Mesh->GetMaterial(0);
            const bool bShore = ShoreMaterial && Current &&
                (Current == ShoreMaterial || Current->GetMaterial() == ShoreMaterial->GetMaterial());
            const bool bRock = RockMaterial && Current &&
                (Current == RockMaterial || Current->GetMaterial() == RockMaterial->GetMaterial());
            if (!bShore && !bRock)
            {
                continue;
            }
            UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Current);
            if (!MID)
            {
                MID = Mesh->CreateDynamicMaterialInstance(0, bShore ? ShoreMaterial.Get() : RockMaterial.Get());
            }
            if (MID)
            {
                ShoreMIDs.Add(MID);
                ++BoundMeshes;
            }
        }
    }
}

void ALivingShore::Publish()
{
    if (!IsValid(Water))
    {
        return;
    }
    if (ShoreMIDs.Num() == 0)
    {
        BindMaterials();
    }
    for (UMaterialInstanceDynamic* MID : ShoreMIDs)
    {
        if (MID)
        {
            Water->ApplyPublishedParameters(*MID);
        }
    }
}

void ALivingShore::DrawWaterline() const
{
    if (!IsValid(Water) || !GetWorld())
    {
        return;
    }
    for (int32 JY = -8; JY <= 16; JY += 2)
    {
        FVector Previous = FVector::ZeroVector;
        bool bHave = false;
        for (int32 IX = 40; IX <= 180; ++IX)
        {
            const float X = IX * 10.f;
            const float Y = JY * 100.f;
            FLabSurfaceSample Sample;
            if (!Water->SampleWaterSurface(FVector(X, Y, 0), Sample))
            {
                continue;
            }
            // Analytic shelf is duplicated only for the debug polyline.
            const float ShoreY = 11.f + 2.6f * FMath::Sin(0.29f * Y / 100.f) + 1.2f * FMath::Sin(0.62f * Y / 100.f);
            const float Fade = FMath::Clamp((X / 100.f + 17.f) / 18.f, 0.f, 1.f);
            const float Smooth = Fade * Fade * (3.f - 2.f * Fade);
            const float D = 11.f - X / 100.f + (ShoreY - 11.f) * Smooth;
            const float Bank = 0.64f * FMath::Exp(-((X / 100.f - 3.f) * (X / 100.f - 3.f) + (Y / 100.f - 8.f) * (Y / 100.f - 8.f)) / 25.f);
            const float Slope = -0.16f * D - 0.038f * FMath::Square(FMath::Max(0.f, D - 12.f));
            const float Bed = 100.f * FMath::Clamp(Slope + Bank + 0.07f * FMath::Sin(2.f * X / 100.f + 0.8f * Y / 100.f), -16.f, 3.8f);
            if (Sample.HeightCm >= Bed)
            {
                const FVector Point(X, Y, Sample.HeightCm);
                if (bHave)
                {
                    DrawDebugLine(GetWorld(), Previous, Point, FColor::Cyan, false, 0, 0, 2.f);
                }
                Previous = Point;
                bHave = true;
            }
        }
    }
}
