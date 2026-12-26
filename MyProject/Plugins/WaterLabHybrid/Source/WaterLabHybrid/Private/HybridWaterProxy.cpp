#include "HybridWaterProxy.h"

#include "BuoyancyComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "LagoonSurface.h"
#include "LagoonWaterWaves.h"
#include "WaterBodyComponent.h"
#include "WaterBodyCustomActor.h"
#include "WaterSplineComponent.h"
#include "WaterSplineMetadata.h"

AHybridWaterProxy::AHybridWaterProxy()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PrePhysics;
    OverlapVolume = CreateDefaultSubobject<UBoxComponent>(TEXT("OverlapVolume"));
    SetRootComponent(OverlapVolume);
    OverlapVolume->SetBoxExtent(FVector(5500.f, 5500.f, 2000.f));
    OverlapVolume->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    OverlapVolume->SetCollisionObjectType(ECC_WorldStatic);
    OverlapVolume->SetCollisionResponseToAllChannels(ECR_Ignore);
    OverlapVolume->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Overlap);
    OverlapVolume->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Overlap);
    OverlapVolume->SetGenerateOverlapEvents(true);
    OverlapVolume->SetHiddenInGame(true);
}

void AHybridWaterProxy::BeginPlay()
{
    Super::BeginPlay();
    OverlapVolume->OnComponentBeginOverlap.AddDynamic(this, &AHybridWaterProxy::OnOverlapBegin);
    OverlapVolume->OnComponentEndOverlap.AddDynamic(this, &AHybridWaterProxy::OnOverlapEnd);
    ConfigureProxy();
    RegisterOverlappingBodies();
    if (IsValid(Lagoon))
    {
        AddTickPrerequisiteActor(Lagoon);
    }
}

void AHybridWaterProxy::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (!IsValid(WaterBody) || !IsValid(Waves))
    {
        ConfigureProxy();
    }
    HideNativeRendering();
    RegisterOverlappingBodies();
}

UStaticMesh* AHybridWaterProxy::LoadProxyMesh() const
{
    return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
}

void AHybridWaterProxy::ConfigureProxy()
{
    UWorld* World = GetWorld();
    if (!World)
    {
        return;
    }

    if (!IsValid(Lagoon))
    {
        for (TActorIterator<ALagoonSurface> It(World); It; ++It)
        {
            Lagoon = *It;
            break;
        }
    }

    if (!IsValid(WaterBody))
    {
        for (TActorIterator<AWaterBodyCustom> It(World); It; ++It)
        {
            WaterBody = *It;
            break;
        }
    }

    if (!IsValid(WaterBody))
    {
        FActorSpawnParameters Params;
        Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        WaterBody = World->SpawnActor<AWaterBodyCustom>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
        if (WaterBody)
        {
            WaterBody->SetActorLabel(TEXT("Water | Hidden native proxy"));
        }
    }

    if (!IsValid(WaterBody))
    {
        return;
    }

    if (!IsValid(Waves))
    {
        Waves = NewObject<ULagoonWaterWaves>(this, TEXT("LagoonWaterWaves"));
    }
    Waves->Lagoon = Lagoon;
    WaterBody->SetWaterWaves(Waves);

    UWaterBodyComponent* Component = WaterBody->GetWaterBodyComponent();
    if (!Component)
    {
        return;
    }

    if (UStaticMesh* Mesh = LoadProxyMesh())
    {
        Component->SetWaterMeshOverride(Mesh);
    }

    Component->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Component->SetGenerateOverlapEvents(true);
    Component->SetCollisionProfileName(TEXT("WaterBodyCollision"));
    WaterBody->SetActorEnableCollision(true);

    FOnWaterBodyChangedParams Changed;
    Changed.bShapeOrPositionChanged = true;
    Component->UpdateAll(Changed);

    // 100 cm cube scaled to cover the 100 m lagoon with enough height for overlap.
    for (UPrimitiveComponent* Collision : Component->GetCollisionComponents(false))
    {
        if (!Collision)
        {
            continue;
        }
        Collision->SetWorldScale3D(FVector(110.f, 110.f, 8.f));
        Collision->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Collision->SetGenerateOverlapEvents(true);
        Collision->SetCollisionProfileName(TEXT("WaterBodyCollision"));
        Collision->SetHiddenInGame(true);
        Collision->SetVisibility(false);
        Collision->SetCastShadow(false);
    }

    if (UWaterSplineComponent* Spline = WaterBody->GetWaterSpline())
    {
        const int32 Count = Spline->GetNumberOfSplinePoints();
        for (int32 Index = 0; Index < Count; ++Index)
        {
            FVector Point = Spline->GetLocationAtSplinePoint(Index, ESplineCoordinateSpace::World);
            Point.Z = Lagoon ? Lagoon->GetActorLocation().Z : 0.f;
            Spline->SetLocationAtSplinePoint(Index, Point, ESplineCoordinateSpace::World, false);
        }
        Spline->UpdateSpline();
    }

    if (UWaterSplineMetadata* Metadata = Component->GetWaterSplineMetadata())
    {
        for (int32 Index = 0; Index < Metadata->Depth.Points.Num(); ++Index)
        {
            Metadata->Depth.Points[Index].OutVal = 400.f;
        }
    }

    HideNativeRendering();
    RegisterOverlappingBodies();
}

void AHybridWaterProxy::RegisterOverlappingBodies()
{
    if (!IsValid(WaterBody) || !OverlapVolume)
    {
        return;
    }
    TArray<AActor*> Overlapping;
    OverlapVolume->GetOverlappingActors(Overlapping);
    for (AActor* Actor : Overlapping)
    {
        if (UBuoyancyComponent* Buoyancy = Actor ? Actor->FindComponentByClass<UBuoyancyComponent>() : nullptr)
        {
            Buoyancy->EnteredWaterBody(WaterBody->GetWaterBodyComponent());
        }
    }
}

void AHybridWaterProxy::OnOverlapBegin(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor,
                                       UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep,
                                       const FHitResult& SweepResult)
{
    if (!IsValid(WaterBody) || !OtherActor)
    {
        return;
    }
    if (UBuoyancyComponent* Buoyancy = OtherActor->FindComponentByClass<UBuoyancyComponent>())
    {
        Buoyancy->EnteredWaterBody(WaterBody->GetWaterBodyComponent());
    }
}

void AHybridWaterProxy::OnOverlapEnd(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor,
                                     UPrimitiveComponent* OtherComp, int32 OtherBodyIndex)
{
    if (!IsValid(WaterBody) || !OtherActor)
    {
        return;
    }
    if (UBuoyancyComponent* Buoyancy = OtherActor->FindComponentByClass<UBuoyancyComponent>())
    {
        Buoyancy->ExitedWaterBody(WaterBody->GetWaterBodyComponent());
    }
}

void AHybridWaterProxy::HideNativeRendering()
{
    if (!IsValid(WaterBody))
    {
        return;
    }
    WaterBody->SetActorHiddenInGame(true);
    WaterBody->SetActorEnableCollision(true);
    TArray<UPrimitiveComponent*> Primitives;
    WaterBody->GetComponents<UPrimitiveComponent>(Primitives);
    for (UPrimitiveComponent* Primitive : Primitives)
    {
        if (!Primitive)
        {
            continue;
        }
        Primitive->SetVisibility(false);
        Primitive->SetHiddenInGame(true);
        Primitive->SetCastShadow(false);
        Primitive->SetRenderInMainPass(false);
        Primitive->SetRenderCustomDepth(false);
    }
    if (UWaterBodyComponent* Component = WaterBody->GetWaterBodyComponent())
    {
        Component->SetVisibility(false);
        Component->SetHiddenInGame(true);
        for (UPrimitiveComponent* Collision : Component->GetCollisionComponents(false))
        {
            if (Collision)
            {
                Collision->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
                Collision->SetGenerateOverlapEvents(true);
            }
        }
    }
}

bool AHybridWaterProxy::QueryNativeSurface(FVector WorldLocation, FVector& OutSurface, FVector& OutNormal, float& OutDepth) const
{
    OutSurface = WorldLocation;
    OutNormal = FVector::UpVector;
    OutDepth = 0.f;
    if (!IsValid(WaterBody) || !WaterBody->GetWaterBodyComponent())
    {
        return false;
    }

    const EWaterBodyQueryFlags Flags =
        EWaterBodyQueryFlags::ComputeLocation
        | EWaterBodyQueryFlags::ComputeNormal
        | EWaterBodyQueryFlags::ComputeDepth
        | EWaterBodyQueryFlags::IncludeWaves;
    const TValueOrError<FWaterBodyQueryResult, EWaterBodyQueryError> Result =
        WaterBody->GetWaterBodyComponent()->TryQueryWaterInfoClosestToWorldLocation(WorldLocation, Flags);
    if (!Result.HasValue())
    {
        return false;
    }
    const FWaterBodyQueryResult& Query = Result.GetValue();
    OutSurface = Query.GetWaterSurfaceLocation();
    OutNormal = Query.GetWaterSurfaceNormal();
    OutDepth = Query.GetWaterSurfaceDepth();
    return true;
}
