#pragma once

#include "SpaceArcadeCard.h"
#include <cmath>

namespace Arcade
{
	enum class EResult { Ok, Stale, Full, Short, Busy, Miss, Wait };
	enum class EUse { None, Parcel, Slip, Start, Stop, Dispatch, Receipt, Waiting, Luggage, Press };
	static constexpr int Tempo=0;

	struct FOffer
	{
		int Address=0;
		int Side=0;
		int Shop=-1;
		int Type=-1;
		int Price=0;
		bool Valid() const
		{
			return Address>0 && (Side==-1 || Side==1) && FSpaceArcadeCard::Valid(Shop)
				&& Type>=0 && Price>0 && Price<=100000;
		}
		bool Matches(const FOffer& Other) const
		{
			return Address==Other.Address && Side==Other.Side && Shop==Other.Shop
				&& Type==Other.Type && Price==Other.Price;
		}
	};

	class FOrder
	{
	public:
		bool Pending() const { return Active.Valid(); }
		bool At(int Address,int Side) const
		{
			return Pending() && Active.Address==Address && Active.Side==Side;
		}
		const FOffer& Ticket() const { return Active; }
		unsigned Revision() const { return Generation; }
		bool Current(const FSpaceArcadeCard& Card) const
		{
			return Pending() && Epoch==Card.Session();
		}

		template<class Wallet,class Pack>
		EResult Reserve(unsigned Serial,const FOffer& Offer,const FSpaceArcadeCard& Card,
			const Wallet& Money,const Pack& Bag)
		{
			if (Serial!=Generation || !Offer.Valid()) { return EResult::Stale; }
			if (Pending()) { return EResult::Busy; }
			if (Bag.Fits(Offer.Type)<1) { return EResult::Full; }
			if (Money.Credits()<Offer.Price) { return EResult::Short; }
			Active=Offer;
			Epoch=Card.Session();
			++Generation;
			return EResult::Ok;
		}
		void Cancel()
		{
			if (Pending()) { ++Generation; }
			Active={};
		}
		void Validate(const FSpaceArcadeCard& Card,bool SamePlayer,double DistanceM)
		{
			if (!Current(Card) || !SamePlayer || !(DistanceM<=13.)) { Cancel(); }
		}

		template<class Wallet,class Pack>
		EResult Take(unsigned Serial,int Address,int Side,FSpaceArcadeCard& Card,
			Wallet& Money,Pack& Bag)
		{
			if (!Current(Card) || Serial!=Generation || !At(Address,Side)) { return EResult::Stale; }
			if (Bag.Fits(Active.Type)<1) { return EResult::Full; }
			if (!Money.Spend(Active.Price)) { return EResult::Short; }
			if (Bag.Add(Active.Type)!=1)
			{
				Money.Pay(Active.Price);
				return EResult::Full;
			}
			Card.Record(Active.Shop);
			Cancel();
			return EResult::Ok;
		}

	private:
		FOffer Active;
		unsigned Epoch=0;
		unsigned Generation=0;
	};

	// Timers use the same unpaused world clock as Rain House. Nothing in a
	// dialogue advances by a frame count. The player can take another swing
	// or repeat the model train demonstration without consuming anything.
	struct FMechanism
	{
		static constexpr double Period=7.2;
		static constexpr double Trip=5.7;
		static constexpr double Span=1.346;
		static constexpr double Degrees=64.;
		static constexpr double Band=15.;
		double Started=-1.;
		double Sent=-1.;
		bool Returning=false;
		int Address=0;
		unsigned Epoch=0;

		bool Running() const { return Started>=0.; }
		bool Moving() const { return Sent>=0.; }
		bool Active() const { return Running() || Moving(); }
		bool At(const FSpaceArcadeCard& Card,int Plot) const
		{
			return Plot==Address && Card.Session()==Epoch;
		}
		double Needle(double Now) const
		{
			if (!Running()) { return .0; }
			return -Degrees*std::cos((Now-Started)*6.283185307179586/Period);
		}
		bool InBand(double Now) const
		{
			return Running() && Now-Started>.32 && std::abs(Needle(Now))<=Band;
		}
		bool Arrived(double Now) const { return Moving() && Now>=Sent+Trip; }
		double Car(double Now) const
		{
			if (!Moving()) { return Span; }
			const double From=Returning ? -Span : Span;
			if (Now<=Sent) { return From; }
			if (Arrived(Now)) { return -From; }
			const double T=(Now-Sent)/Trip;
			return From*(1.-2.*T*T*(3.-2.*T));
		}

		void Reset() { Started=-1.; Sent=-1.; Address=0; Returning=false; }
		void Start(int Plot,const FSpaceArcadeCard& Card,double Now)
		{
			Reset();
			Address=Plot;
			Epoch=Card.Session();
			Started=Now;
		}
		EResult Stop(int Plot,FSpaceArcadeCard& Card,double Now)
		{
			if (!At(Card,Plot) || !Running()) { return EResult::Stale; }
			if (!InBand(Now)) { return EResult::Miss; }
			Card.Set(Plot,Card.Revision());
			Reset();
			return EResult::Ok;
		}
		void Dispatch(int Plot,const FSpaceArcadeCard& Card,double Now)
		{
			Reset();
			Address=Plot;
			Epoch=Card.Session();
			Sent=Now;
		}
		EResult Retrieve(int Plot,FSpaceArcadeCard& Card,double Now)
		{
			if (!At(Card,Plot) || !Moving() || Returning) { return EResult::Stale; }
			if (!Arrived(Now)) { return EResult::Wait; }
			Card.Collect(Plot,Card.Revision());
			Returning=true;
			Sent=Now;
			return EResult::Ok;
		}
	};
}
