#include "SpaceCounterVisit.h"

#include "Components/SkeletalMeshComponent.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"
#include "SpaceTalkFocus.h"

bool SpaceCounterVisit::Validate(const ASpaceSite& Site, ASpaceCharacter& Walker, const FString& Role,
	const FVector& ExpectedFeetCm, FString& Note)
{
	if (ASpaceNpc::AreNpcsDisabled()) { Note += TEXT(", staff disabled"); return true; }
	const ASpaceNpc* Worker = nullptr;
	double Offset = TNumericLimits<double>::Max();
	for (const auto& Member : Site.Folk())
	{
		const auto* Person = Cast<ASpaceNpc>(Member.Get());
		if (!IsValid(Person) || Person->Trade() != Role || Person->IsDead()) { continue; }
		const double Dist = FVector::Dist(Person->FloorPoint(), ExpectedFeetCm);
		if (Dist < Offset) { Offset = Dist; Worker = Person; }
	}
	if (!Worker)
	{
		Note += FString::Printf(TEXT(", no %s on shift"), *Role);
		return false;
	}
	const FVector Eye = Walker.InteractionHeadCm();
	const FVector Face = Worker->TalkPoint() - Eye;
	const double Dot = FVector::DotProduct(Walker.InteractionAim().GetSafeNormal(), Face.GetSafeNormal());
	const bool bClear = Worker->ClearToSpeak(Walker, Eye);
	const bool bDrawn = Worker->HasVisibleAppearance(.37f);
	const bool bFocus = Walker.IsFocusingOn(Worker) && !Walker.FocusPrompt().IsEmpty();
	const bool bSuccess = Offset < 48. && Dot > .968 && Face.Size() <= SpaceTalkFocus::ReachCm &&
		bClear && bDrawn && bFocus;
	Note += FString::Printf(TEXT(", service_post=%d offset=%.1fcm reach=%.1fcm dot=%.3f clear=%d rendered=%d focus=%d slot=%d"),
		bSuccess, Offset, Face.Size(), Dot, bClear, bDrawn, bFocus, Worker->IsArrivedAtSmartSlot());
	return bSuccess;
}
