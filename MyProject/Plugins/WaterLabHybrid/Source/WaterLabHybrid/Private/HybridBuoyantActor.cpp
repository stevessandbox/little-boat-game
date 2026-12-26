#include "HybridBuoyantActor.h"

#include "BuoyancyComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

AHybridBuoyantActor::AHybridBuoyantActor()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PrePhysics;

    Hull = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Hull"));
    SetRootComponent(Hull);
    Hull->SetMobility(EComponentMobility::Movable);
    Hull->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
    Hull->SetCollisionObjectType(ECC_PhysicsBody);
    Hull->SetCollisionResponseToAllChannels(ECR_Block);
    Hull->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
    Hull->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
    Hull->SetGenerateOverlapEvents(true);
    Hull->SetNotifyRigidBodyCollision(true);

    Visual = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Visual"));
    Visual->SetupAttachment(Hull);
    Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Visual->SetGenerateOverlapEvents(false);

    Buoyancy = CreateDefaultSubobject<UBuoyancyComponent>(TEXT("Buoyancy"));
    // Async buoyancy copies only native Gerstner params. The lagoon adapter
    // is visible to game-thread water queries, so this prototype stays there.
    Buoyancy->bUseAsyncPath = false;
    Buoyancy->BuoyancyData.bCenterPontoonsOnCOM = false;
    Buoyancy->BuoyancyData.BuoyancyCoefficient = 0.35f;
    Buoyancy->BuoyancyData.BuoyancyDamp = 800.f;
    Buoyancy->BuoyancyData.BuoyancyDamp2 = 1.f;
    Buoyancy->BuoyancyData.MaxBuoyantForce = 5000000.f;
    Buoyancy->BuoyancyData.bApplyDragForcesInWater = true;
    Buoyancy->BuoyancyData.bApplyRiverForces = false;
}

void AHybridBuoyantActor::ConfigureForKind()
{
    UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
    Buoyancy->BuoyancyData.Pontoons.Reset();

    if (Kind == EHybridFloatKind::Crate)
    {
        Hull->SetStaticMesh(Cube);
        if (UMaterialInterface* ShapeMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")))
        {
            Hull->SetMaterial(0, ShapeMat);
        }
        Hull->SetRelativeScale3D(FVector(0.8f, 0.8f, 0.5f));
        Hull->SetMassOverrideInKg(NAME_None, 22.f, true);
        Visual->SetStaticMesh(nullptr);
        Visual->SetVisibility(false);
        const float Z = -18.f;
        const float XY = 22.f;
        const float Radius = 20.f;
        Buoyancy->AddCustomPontoon(Radius, FVector(XY, XY, Z));
        Buoyancy->AddCustomPontoon(Radius, FVector(XY, -XY, Z));
        Buoyancy->AddCustomPontoon(Radius, FVector(-XY, XY, Z));
        Buoyancy->AddCustomPontoon(Radius, FVector(-XY, -XY, Z));
        Buoyancy->BuoyancyData.BuoyancyCoefficient = 2.4f;
        Buoyancy->BuoyancyData.BuoyancyDamp = 200.f;
    }
    else
    {
        Hull->SetStaticMesh(Cube);
        Hull->SetRelativeScale3D(FVector(4.2f, 1.6f, 0.45f));
        Hull->SetMassOverrideInKg(NAME_None, 70.f, true);
        Hull->SetLinearDamping(1.4f);
        Hull->SetAngularDamping(2.4f);
        Hull->SetVisibility(false);
        if (VisualMesh)
        {
            Visual->SetStaticMesh(VisualMesh);
            Visual->SetVisibility(true);
        }
        const TArray<TPair<FVector, float>> Stations = {
            { FVector(155.f, -18.f, -16.f), 0.50f },
            { FVector(155.f,  18.f, -16.f), 0.50f },
            { FVector( 75.f, -58.f, -18.f), 0.90f },
            { FVector( 75.f,  58.f, -18.f), 0.90f },
            { FVector(-48.f, -68.f, -20.f), 1.00f },
            { FVector(-48.f,  68.f, -20.f), 1.00f },
            { FVector(-145.f,-44.f, -18.f), 0.70f },
            { FVector(-145.f, 44.f, -18.f), 0.70f }
        };
        for (const TPair<FVector, float>& Station : Stations)
        {
            Buoyancy->AddCustomPontoon(28.f * Station.Value + 12.f, Station.Key);
        }
        Buoyancy->BuoyancyData.BuoyancyCoefficient = 2.2f;
        Buoyancy->BuoyancyData.BuoyancyDamp = 250.f;
    }
}

void AHybridBuoyantActor::PostInitializeComponents()
{
    Super::PostInitializeComponents();
    if (!HasAnyFlags(RF_ClassDefaultObject))
    {
        Hull->SetEnableGravity(true);
        Hull->SetLinearDamping(0.6f);
        Hull->SetAngularDamping(1.2f);
        Hull->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        Hull->SetGenerateOverlapEvents(true);
        ConfigureForKind();
        Hull->SetSimulatePhysics(true);
    }
}

void AHybridBuoyantActor::BeginPlay()
{
    Super::BeginPlay();
    Hull->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
    Hull->SetEnableGravity(true);
    Hull->SetSimulatePhysics(true);
    Hull->WakeAllRigidBodies();
    Buoyancy->UpdatePontoonCoefficients();
    // Keep the driven boat inside the lagoon patch for the 20 s Play.
    if (Kind == EHybridFloatKind::Boat)
    {
        // Keep the test boat in a clear offshore lane, away from the crates.
        SetActorLocation(FVector(-3600.f, -400.f, 40.f));
        Hull->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
        if (bDriveForward)
        {
            DriveForce = 3500.f;
        }
    }
    else
    {
        Hull->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
    }
}

void AHybridBuoyantActor::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (bDriveForward && Hull && Hull->IsSimulatingPhysics())
    {
        Hull->AddForce(GetActorForwardVector() * DriveForce);
    }
}
