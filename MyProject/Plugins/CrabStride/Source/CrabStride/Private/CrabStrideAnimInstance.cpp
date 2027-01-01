#include "CrabStrideAnimInstance.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"

void FCrabStrideAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	if (const UCrabStrideAnimInstance* Inst = Cast<UCrabStrideAnimInstance>(InAnimInstance))
	{
		IdleAnim = Inst->IdleAnim;
		WalkAnim = Inst->WalkAnim;
		WalkWeight = Inst->WalkWeight;
		IdleTime = Inst->IdleTime;
		WalkTime = Inst->WalkTime;
	}
}

bool FCrabStrideAnimProxy::Evaluate(FPoseContext& Output)
{
	Output.ResetToRefPose();
	if (!IdleAnim)
	{
		return true;
	}

	FPoseContext IdlePose(Output);
	IdlePose.ResetToRefPose();
	FAnimationPoseData IdleData(IdlePose);
	FAnimExtractContext IdleExtract(IdleTime, false, {}, true);
	IdleAnim->GetAnimationPose(IdleData, IdleExtract);

	if (!WalkAnim || WalkWeight <= 0.001f)
	{
		Output.Pose.CopyBonesFrom(IdlePose.Pose);
		Output.Curve.CopyFrom(IdlePose.Curve);
		return true;
	}

	FPoseContext WalkPose(Output);
	WalkPose.ResetToRefPose();
	FAnimationPoseData WalkData(WalkPose);
	FAnimExtractContext WalkExtract(WalkTime, false, {}, true);
	WalkAnim->GetAnimationPose(WalkData, WalkExtract);

	if (WalkWeight >= 0.999f)
	{
		Output.Pose.CopyBonesFrom(WalkPose.Pose);
		Output.Curve.CopyFrom(WalkPose.Curve);
		return true;
	}

	FAnimationPoseData OutData(Output);
	FAnimationRuntime::BlendTwoPosesTogether(IdleData, WalkData, 1.f - WalkWeight, OutData);
	return true;
}

void UCrabStrideAnimInstance::Configure(UAnimSequence* InIdle, UAnimSequence* InWalk)
{
	IdleAnim = InIdle;
	WalkAnim = InWalk;
	IdleTime = 0.f;
	WalkTime = 0.f;
	WalkWeight = 0.f;
	WalkRate = 1.f;
}

void UCrabStrideAnimInstance::SetWalkWeight(float Weight)
{
	WalkWeight = FMath::Clamp(Weight, 0.f, 1.f);
}

void UCrabStrideAnimInstance::SetWalkRate(float Rate)
{
	WalkRate = FMath::Max(Rate, 0.05f);
}

FAnimInstanceProxy* UCrabStrideAnimInstance::CreateAnimInstanceProxy()
{
	return new FCrabStrideAnimProxy(this);
}

void UCrabStrideAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete InProxy;
}

void UCrabStrideAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	if (IdleAnim)
	{
		const float Length = FMath::Max(IdleAnim->GetPlayLength(), 0.01f);
		IdleTime = FMath::Fmod(IdleTime + DeltaSeconds, Length);
	}
	if (WalkAnim)
	{
		const float Length = FMath::Max(WalkAnim->GetPlayLength(), 0.01f);
		WalkTime = FMath::Fmod(WalkTime + DeltaSeconds * WalkRate, Length);
	}
}
