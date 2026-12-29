#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DryInteriorStencilSetup.generated.h"

/**
 * Map-local helper for the Tern dry-interior stencil clip.
 * Unreal exposes Custom Depth stencil as a process-wide console variable,
 * not a World Settings field. This actor enables r.CustomDepth 3 while a
 * stencil map is loaded, including editor free-look, and restores the
 * previous value when that map is unloaded.
 */
UCLASS()
class TERNDRYINTERIOR_API ADryInteriorStencilSetup : public AActor
{
	GENERATED_BODY()

public:
	ADryInteriorStencilSetup();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Destroyed() override;
	virtual void BeginDestroy() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool ShouldTickIfViewportsOnly() const override;

	static void ApplyStencilMode();
	static void RestoreIfUnused(const UWorld* IgnoreWorld = nullptr, const AActor* IgnoreActor = nullptr);

private:
	bool IsRuntimeInstance() const;
};
