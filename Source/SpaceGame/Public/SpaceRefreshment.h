#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

// One shared performance clock for standing, seated, first person and residents.
// A paid portion is consumed on the swallow, never on a click or a pose transition.
namespace SpaceRefreshment
{
	enum class EDrink : std::uint8_t { None, Roast, Spice, Tea };
	constexpr int Cost(EDrink Type)
	{
		return Type == EDrink::Roast ? 3 : Type == EDrink::Spice ? 5 : Type == EDrink::Tea ? 2 : 0;
	}

	struct FPose
	{
		float Lift = 0.f;
		float Tilt = 0.f;
		float Swallow = 0.f;
	};

	inline float Ease(float X)
	{
		X = std::clamp(X, 0.f, 1.f);
		return X * X * (3.f - 2.f * X);
	}

	constexpr float Duration = 2.36f;
	constexpr float SwallowAt = 1.22f;

	inline FPose PoseAt(float T)
	{
		FPose Out;
		Out.Lift = Ease(T / .83f) * (1.f - Ease((T - 1.54f) / .82f));
		Out.Tilt = Ease((T - .68f) / .41f) * (1.f - Ease((T - 1.23f) / .39f));
		Out.Swallow = Ease((T - 1.12f) / .19f) * (1.f - Ease((T - 1.31f) / .26f));
		return Out;
	}

	struct FPortion
	{
		static constexpr int Servings = 3;
		EDrink Drink = EDrink::None;
		int Remaining = 0;
		float Time = -1.f;
		bool bOut = false;

		bool CanReceive() const { return Drink == EDrink::None; }
		bool IsSipping() const { return Time >= 0.f; }
		bool Receive(EDrink Type)
		{
			if (!CanReceive() || Cost(Type) <= 0) { return false; }
			Drink = Type;
			Remaining = Servings;
			bOut = true;
			return true;
		}

		void Stow()
		{
			bOut = false;
			Time = -1.f;
			if (Remaining == 0) { Drink = EDrink::None; }
		}

		bool Resume()
		{
			if (Remaining <= 0 || CanReceive() || bOut) { return false; }
			bOut = true;
			return true;
		}

		bool Sip()
		{
			if (!bOut || IsSipping() || Remaining <= 0) { return false; }
			Time = 0.f;
			return true;
		}

		bool Tick(float Dt)
		{
			if (!IsSipping() || Dt <= 0.f || !std::isfinite(Dt)) { return false; }
			const float Old = Time;
			Time += Dt;
			const bool bDidSwallow = Old < SwallowAt && Time >= SwallowAt;
			if (bDidSwallow) { --Remaining; }
			if (Time >= Duration)
			{
				Time = -1.f;
				if (Remaining <= 0) { Stow(); }
			}
			return bDidSwallow;
		}
	};
}
