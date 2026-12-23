#pragma once

#include "SpaceBodyRig.h"
#include "SpaceDaily.h"

namespace SpaceBody
{
	/** Which hands an everyday act binds to something in the world, and which lie on the body because they should. */
	inline void HandsOfAct(FInput& In, const SpaceDaily::FShown& Shown, double Weight)
	{
		using SpaceDaily::EFrame; using SpaceDaily::FHand;
		// (The palm on the raised knee is on the body, though its place is given from the job.)
		const auto Knee = [](const FHand& H) { return H.In == EFrame::Work && H.At.Z > 24. && H.At.Y < -8. && std::abs(H.At.X) > 15.; };
		// (A cup stays at the lips. A bare hand at a chin that is down on the chest gives way to the chest.)
		const auto World = [&](const FHand& H, int Side) { return H.In == EFrame::Mouth && Shown.Item[Side] == SpaceDaily::EItem::None ? .3 : !Knee(H) && (H.In == EFrame::Work || H.In == EFrame::Rest || H.In == EFrame::Second || H.In == EFrame::Mouth) ? 1. : 0.; };
		const auto Body = [&](const FHand& H) { return Knee(H) || H.In == EFrame::Hip || H.In == EFrame::Chest ? 1. : 0.; };
		const auto Both = [](const FHand& H) { return H.In == EFrame::Other ? 1. : 0.; };
		// (As SpaceDailyActs.h has them: into a trouser pocket, a jacket's, and where a tool goes.)
		const auto Pocket = [](const FHand& H)
		{
			const auto At = [&H](double X, double Y, double Z) { return std::abs(std::abs(H.At.X)-X)+std::abs(H.At.Y-Y)+std::abs(H.At.Z-Z) < .2; };
			return H.In == EFrame::Hip && (At(16.,4.,-7.) || At(12.5,10.5,11.) || At(15.,2.,2.));
		};
		double Link = 0.;
		for (int Side = 0; Side < 2; ++Side)
		{
			const SpaceDaily::FReach& Way = Shown.Hand[Side];
			const double T = std::clamp(double(Way.T), 0., 1.);
			const auto Between = [T](double A, double B) { return A+(B-A)*T; };
			// A hand on its way from one place to another is bound to neither.
			const SpaceDaily::FVec Gap{Way.To.At.X-Way.From.At.X, Way.To.At.Y-Way.From.At.Y, Way.To.At.Z-Way.From.At.Z};
			const bool bStays = Way.From.In == Way.To.In && Gap.X*Gap.X+Gap.Y*Gap.Y+Gap.Z*Gap.Z < 36.;
			In.Hold[Side] = float((bStays ? Between(World(Way.From, Side), World(Way.To, Side)) : World(Way.From, Side)*(1.-Ease(0., .3, T))+World(Way.To, Side)*Ease(.7, 1., T))*Weight);
			In.OnBody[Side] = float(Between(Body(Way.From), Body(Way.To))*Weight);
			if ((Pocket(Way.To) && T > .45) || (Pocket(Way.From) && T < .55)) { In.Pockets |= 1u<<Side; }
			Link = std::max(Link, Between(Both(Way.From), Both(Way.To))*Weight);
			In.From[Side] = std::uint8_t(Way.From.In); In.To[Side] = std::uint8_t(Way.To.In);
			In.Item[Side] = std::uint8_t(Shown.Item[Side]); In.T[Side] = float(T);
		}
		In.Link = float(Link);
	}
}
