#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "CrabStrideAnimInstance.generated.h"

class UAnimSequence;

/** Blends Prototype 17 idle and walk without restarting clips. */
struct FCrabStrideAnimProxy : public FAnimInstanceProxy
{
	FCrabStrideAnimProxy() = default;
	explicit FCrabStrideAnimProxy(UAnimInstance* InAnimInstance)
		: FAnimInstanceProxy(InAnimInstance)
	{
	}

	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	UAnimSequence* IdleAnim = nullptr;
	UAnimSequence* WalkAnim = nullptr;
	float WalkWeight = 0.f;
	float IdleTime = 0.f;
	float WalkTime = 0.f;
};

UCLASS()
class CRABSTRIDE_API UCrabStrideAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	void Configure(UAnimSequence* InIdle, UAnimSequence* InWalk);
	void SetWalkWeight(float Weight);
	void SetWalkRate(float Rate);

	float GetWalkWeight() const { return WalkWeight; }

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	UPROPERTY(Transient) TObjectPtr<UAnimSequence> IdleAnim;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> WalkAnim;

	float WalkWeight = 0.f;
	float WalkRate = 1.f;
	float IdleTime = 0.f;
	float WalkTime = 0.f;

	friend struct FCrabStrideAnimProxy;
};
