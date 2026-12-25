#include "ShallowWash.h"

#include "Components/PrimitiveComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "LagoonSurface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Parse.h"
#include "WashConnect.h"
#include "WashRun.h"

AShallowWash::AShallowWash()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PostPhysics;
    USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("WashRoot"));
    SetRootComponent(Root);
    WashMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WashMesh"));
    WashMesh->SetupAttachment(Root);
    WashMesh->SetMobility(EComponentMobility::Movable);
    WashMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    WashMesh->SetGenerateOverlapEvents(false);
    WashMesh->SetCastShadow(false);
}

void AShallowWash::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    EnableOccluders();
    if (!IsRunningCommandlet())
    {
        BindMaterial();
        Publish();
    }
}

void AShallowWash::BeginPlay()
{
    Super::BeginPlay();
    if (IsValid(Water))
    {
        AddTickPrerequisiteActor(Water);
    }
    EnableOccluders();
    BindMaterial();
    Publish();
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(), TEXT("WashHide")))
    {
        WashMesh->SetVisibility(false);
        WashMesh->SetHiddenInGame(true);
    }
    FString Mode;
    if (FParse::Value(FCommandLine::Get(), TEXT("WashRun="), Mode))
    {
        Run = MakeShared<FWashRun>();
        Run->Start(*this, Mode);
    }
#endif
}

bool AShallowWash::ConnectEnabled() const
{
    if (!bEnableConnect)
    {
        return false;
    }
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(), TEXT("WashUnconnected")))
    {
        return false;
    }
#endif
    return true;
}

void AShallowWash::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    Publish();
#if !UE_BUILD_SHIPPING
    if (Run)
    {
        Run->Step(*this);
    }
#endif
}

void AShallowWash::BindMaterial()
{
    WashMID = nullptr;
    BoundMeshes = 0;
    if (!WashMesh || !WashMaterial)
    {
        return;
    }
    if (WashMesh->GetMaterial(0) != WashMaterial)
    {
        WashMesh->SetMaterial(0, WashMaterial);
    }
    WashMID = WashMesh->CreateDynamicMaterialInstance(0, WashMaterial);
    if (WashMID)
    {
        BoundMeshes = 1;
        if (ConnectEnabled())
        {
            if (!Connect)
            {
                Connect = MakeShared<FWashConnect>();
            }
            Connect->EnsureResources();
            Connect->Bind(*WashMID, true);
        }
        else
        {
            WashMID->SetScalarParameterValue(TEXT("ConnectAmount"), 0.f);
            ConnectUpdateMs = 0.f;
        }
    }
}

void AShallowWash::EnableOccluders()
{
    if (IConsoleVariable* CustomDepth = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CustomDepth")))
    {
        if (CustomDepth->GetInt() < 1)
        {
            CustomDepth->Set(2, ECVF_SetByCode);
        }
    }
    UWorld* World = GetWorld();
    if (!World)
    {
        return;
    }
    if (IsValid(Water))
    {
        // The lagoon grid covers the cove, including under the beach. If it
        // writes CustomDepth, the 1.5 cm wash sits behind that depth and the
        // sheet is discarded along the join. Hide the wash under deep water
        // with the coverage fade instead.
        TInlineComponentArray<UPrimitiveComponent*> WaterPrimitives(Water);
        for (UPrimitiveComponent* Primitive : WaterPrimitives)
        {
            if (Primitive && Primitive->bRenderCustomDepth)
            {
                Primitive->SetRenderCustomDepth(false);
            }
        }
    }
    for (TActorIterator<AActor> It(World); It; ++It)
    {
        AActor* Actor = *It;
        if (!IsValid(Actor) || Actor == this || Actor == Water)
        {
            continue;
        }
        bool bSandShelf = false;
        TInlineComponentArray<UStaticMeshComponent*> Meshes(Actor);
        for (UStaticMeshComponent* Mesh : Meshes)
        {
            if (Mesh && Mesh->GetStaticMesh() && Mesh->GetStaticMesh()->GetName().Contains(TEXT("SM_Shelf")))
            {
                bSandShelf = true;
                break;
            }
        }
        TInlineComponentArray<UPrimitiveComponent*> Primitives(Actor);
        for (UPrimitiveComponent* Primitive : Primitives)
        {
            if (!Primitive || Primitive == WashMesh)
            {
                continue;
            }
            if (bSandShelf)
            {
                if (Primitive->bRenderCustomDepth)
                {
                    Primitive->SetRenderCustomDepth(false);
                }
                continue;
            }
            if (!Primitive->bRenderCustomDepth)
            {
                Primitive->SetRenderCustomDepth(true);
            }
        }
    }
}

void AShallowWash::Publish()
{
    if (!IsValid(Water))
    {
        return;
    }
    if (!WashMID)
    {
        BindMaterial();
    }
    if (WashMID)
    {
        Water->ApplyPublishedParameters(*WashMID);
        if (ConnectEnabled())
        {
            if (!Connect)
            {
                Connect = MakeShared<FWashConnect>();
            }
            Connect->Update(*Water, *WashMID, GetWorld() ? GetWorld()->GetDeltaSeconds() : 0.016f, true);
            ConnectUpdateMs = Connect->LastUpdateMs;
        }
        else
        {
            WashMID->SetScalarParameterValue(TEXT("ConnectAmount"), 0.f);
            ConnectUpdateMs = 0.f;
        }
    }
}
