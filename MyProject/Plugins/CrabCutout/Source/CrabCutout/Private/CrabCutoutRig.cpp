#include "CrabCutoutRig.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"

namespace
{
	constexpr float CanvasWidth = 1024.f;
	constexpr float CanvasHeight = 768.f;
	constexpr float IdleOpaqueWidth = 751.f;
	constexpr float GroundV = 700.f / 768.f;
	constexpr float ShadowWidth = 74.f;
	constexpr float ShadowHeight = 50.f;
	constexpr float ShadowLift = 0.45f;
	constexpr float FootSink = 0.55f;

	TAutoConsoleVariable<float> CVarPresentScale(
		TEXT("crab.Cutout.PresentScale"),
		1.5f,
		TEXT("Prototype 16 presentation scale. LandWildlife simulation stays at 64 cm."),
		ECVF_Default);

	FVector CardPivotOffset(float PivotU, float PivotV, float CardW, float CardH)
	{
		// Engine plane V increases opposite local Y, so the ground pivot uses PivotV - 0.5.
		return FVector((0.5f - PivotU) * CardW, (PivotV - 0.5f) * CardH, 0.f);
	}
}

ACrabCutoutRig::ACrabCutoutRig()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	SetActorEnableCollision(false);
}

void ACrabCutoutRig::Build(
	UStaticMesh* Plane,
	UMaterialInterface* ShadowMaterial,
	UMaterialInterface* IdleMaterial,
	UMaterialInterface* ScuttleAMaterial,
	UMaterialInterface* ScuttleBMaterial,
	UMaterialInterface* AlertMaterial,
	UMaterialInterface* ThreatMaterial,
	UMaterialInterface* RetreatMaterial)
{
	if (bBuilt || !Plane)
	{
		return;
	}

	IdleMat = IdleMaterial;
	ScuttleAMat = ScuttleAMaterial;
	ScuttleBMat = ScuttleBMaterial;
	AlertMat = AlertMaterial;
	ThreatMat = ThreatMaterial;
	RetreatMat = RetreatMaterial;

	Shadow = NewObject<UStaticMeshComponent>(this, TEXT("Shadow"));
	Shadow->SetStaticMesh(Plane);
	Shadow->SetMaterial(0, ShadowMaterial);
	Shadow->SetMobility(EComponentMobility::Movable);
	Shadow->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Shadow->SetCanEverAffectNavigation(false);
	Shadow->SetGenerateOverlapEvents(false);
	Shadow->SetCastShadow(false);
	Shadow->SetReceivesDecals(false);
	Shadow->SetupAttachment(Root);
	Shadow->RegisterComponent();
	Shadow->SetUsingAbsoluteRotation(true);
	Shadow->SetRelativeLocation(FVector(0.f, 0.f, ShadowLift));
	Shadow->SetWorldRotation(FRotator::ZeroRotator);
	Shadow->SetRelativeScale3D(FVector(ShadowWidth / 100.f, ShadowHeight / 100.f, 1.f));
	Shadow->SetCastShadow(false);
	Shadow->bCastDynamicShadow = false;

	Sprite = NewObject<UStaticMeshComponent>(this, TEXT("Sprite"));
	Sprite->SetStaticMesh(Plane);
	Sprite->SetMaterial(0, IdleMat);
	Sprite->SetMobility(EComponentMobility::Movable);
	Sprite->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sprite->SetCanEverAffectNavigation(false);
	Sprite->SetGenerateOverlapEvents(false);
	Sprite->SetCastShadow(false);
	Sprite->SetReceivesDecals(false);
	Sprite->SetupAttachment(Root);
	Sprite->RegisterComponent();
	// Engine plane lies in XY. Roll -90 stands it up with U horizontal and V up.
	Sprite->SetRelativeRotation(FRotator(0.f, 0.f, -90.f));

	bBuilt = true;
}

UMaterialInterface* ACrabCutoutRig::MaterialForPose(ECrabCutoutPose Pose) const
{
	switch (Pose)
	{
	case ECrabCutoutPose::ScuttleA: return ScuttleAMat;
	case ECrabCutoutPose::ScuttleB: return ScuttleBMat;
	case ECrabCutoutPose::Alert: return AlertMat;
	case ECrabCutoutPose::Threat: return ThreatMat;
	case ECrabCutoutPose::Retreat: return RetreatMat;
	default: return IdleMat;
	}
}

ECrabCutoutPose ACrabCutoutRig::ChoosePose(float Phase, float Gait, float Speed, float Fear, int32 State) const
{
	if (State == 3 || State == 4)
	{
		return ECrabCutoutPose::Retreat;
	}
	if (Fear >= 0.55f)
	{
		return ECrabCutoutPose::Threat;
	}
	if (Fear >= 0.22f)
	{
		return ECrabCutoutPose::Alert;
	}
	if (Gait > 0.22f || Speed > 6.f)
	{
		const float Cycle = FMath::Fmod(FMath::Abs(Phase), UE_TWO_PI);
		return Cycle < UE_PI ? ECrabCutoutPose::ScuttleA : ECrabCutoutPose::ScuttleB;
	}
	return ECrabCutoutPose::Idle;
}

void ACrabCutoutRig::Pose(
	const FVector& Location,
	float FaceYaw,
	float SizeCm,
	float Phase,
	float Gait,
	float Speed,
	float Fear,
	int32 State,
	const FVector& CameraLocation)
{
	if (!bBuilt || !Sprite)
	{
		return;
	}

	const ECrabCutoutPose NextPose = ChoosePose(Phase, Gait, Speed, Fear, State);
	if (NextPose != CurrentPose)
	{
		if (UMaterialInterface* Material = MaterialForPose(NextPose))
		{
			Sprite->SetMaterial(0, Material);
		}
		CurrentPose = NextPose;
	}

	const float PresentScale = FMath::Clamp(CVarPresentScale.GetValueOnGameThread(), 0.5f, 3.f);
	const float DrawSize = SizeCm * PresentScale;
	const float SizeScale = FMath::Max(DrawSize / 64.f, 0.05f);
	const float CardW = DrawSize * (CanvasWidth / IdleOpaqueWidth);
	const float CardH = CardW * (CanvasHeight / CanvasWidth);
	const FVector Pivot = CardPivotOffset(0.5f, GroundV, CardW, CardH);
	// Roll -90 maps local Y to world up, so the ground pivot lifts the card onto the sand.
	const FRotator Stand(0.f, 0.f, -90.f);
	const FVector LocalPivot = Stand.RotateVector(Pivot);

	FVector ToCamera = CameraLocation - Location;
	ToCamera.Z = 0.f;
	if (ToCamera.IsNearlyZero())
	{
		ToCamera = FVector(1.f, 0.f, 0.f);
	}
	const float CameraYaw = ToCamera.Rotation().Yaw;
	const FVector FaceDir(FMath::Cos(FMath::DegreesToRadians(FaceYaw)), FMath::Sin(FMath::DegreesToRadians(FaceYaw)), 0.f);
	const FVector CameraRight = FRotationMatrix(FRotator(0.f, CameraYaw, 0.f)).GetUnitAxis(EAxis::Y);
	const bool bFlip = FVector::DotProduct(FaceDir, CameraRight) < 0.f;

	// After Roll -90 the plane faces actor -Y, so yaw CameraYaw+90 faces the camera.
	SetActorLocationAndRotation(Location, FRotator(0.f, CameraYaw + 90.f, 0.f));
	SetActorScale3D(FVector::OneVector);

	Sprite->SetRelativeRotation(Stand);
	Sprite->SetRelativeLocation(LocalPivot + FVector(0.f, 0.f, -FootSink));
	// Negative height flips V so the painted crab stands upright on the plane.
	Sprite->SetRelativeScale3D(FVector((bFlip ? -CardW : CardW) / 100.f, -CardH / 100.f, 1.f));

	if (Shadow)
	{
		Shadow->SetRelativeLocation(FVector(0.f, 0.f, ShadowLift));
		Shadow->SetWorldRotation(FRotator::ZeroRotator);
		Shadow->SetRelativeScale3D(FVector(ShadowWidth * SizeScale / 100.f, ShadowHeight * SizeScale / 100.f, 1.f));
	}
}
