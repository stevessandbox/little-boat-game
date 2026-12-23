#include "FloatingBoat.h"
#include "BoatRun.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "MooredBuoyancyComponent.h"

AFloatingBoat::AFloatingBoat()
{
    // The actor tick is reserved for the opt-in diagnostic harness.
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = false;
    PrimaryActorTick.TickGroup = TG_PostUpdateWork;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Waterline")));
    RootComponent->SetMobility(EComponentMobility::Movable);
    Visual = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BoatVisual"));
    Visual->SetupAttachment(RootComponent);
    Visual->SetMobility(EComponentMobility::Movable);
    Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Buoyancy = CreateDefaultSubobject<UMooredBuoyancyComponent>(TEXT("Buoyancy"));
}

void AFloatingBoat::BeginPlay()
{
    Super::BeginPlay();
#if !UE_BUILD_SHIPPING
    FString Mode;
    if (FParse::Value(FCommandLine::Get(), TEXT("BoatRun="), Mode))
    {
        Run = MakeShared<FBoatRun>();
        Run->Start(*this, Mode);
        SetActorTickEnabled(true);
    }
#endif
}

void AFloatingBoat::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
#if !UE_BUILD_SHIPPING
    if (Run)
    {
        Run->Step(*this);
    }
#endif
}
