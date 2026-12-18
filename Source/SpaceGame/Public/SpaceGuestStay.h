#pragma once

// One traveller, one key and one refundable deposit. Persist the key with
// the player's books, independent of the current ship or streamed city.
class FSpaceGuestStay
{
public:
	enum class EPlate : int { None, Looking, Found, Developed };
	enum class EBooking { Accepted, Busy, Expired, Unavailable, Insufficient };

	static constexpr int Deposit = 120;
	static constexpr bool Offered(int Room) { return Room == 201 || Room == 302; }
	static constexpr bool ValidHost(int Host)
	{
		// Stable plot IDs from the Meridian NEXT full-shell manifest.
		for (const auto Address : Addresses) { if (Address == Host) { return true; } }
		return false;
	}

	enum class EStudy : int { Missing = -1, Book, Telescope, Easel, Harbour };
	enum class EGuess { Expired, TryAgain, Already, Earned };
	// Stable mapping to the four furnished salon layouts, regardless of
	// component order at load time. The two occupied rooms have no key.
	static constexpr EStudy Salon(int Address, int Suite)
	{
		int Style = Suite == 201 ? 0 : 3;
		if (Offered(Suite))
		{
			for (int Plot : Addresses)
			{
				if (Plot == Address) { return static_cast<EStudy>(Style); }
				Style = (Style + 3) % 4;
			}
		}
		return EStudy::Missing;
	}
	EStudy CurrentStudy() const { return Salon(Building,Number); }
	bool Stamped(EStudy Type) const
	{
		return Type >= EStudy::Book && Type <= EStudy::Harbour && (Imprints & (1<<static_cast<int>(Type)))!=0;
	}
	int StampCount() const
	{
		return int(Stamped(EStudy::Book)) + int(Stamped(EStudy::Telescope))
			+ int(Stamped(EStudy::Easel)) + int(Stamped(EStudy::Harbour));
	}
	EGuess Identify(unsigned Receipt, int Address, EStudy Object, int Answer)
	{
		if (Receipt!=Generation || !Building || Address!=Building || Object==EStudy::Missing || CurrentStudy()!=Object)
		{
			return EGuess::Expired;
		}
		if (Stamped(Object)) { return EGuess::Already; }
		// The round bookmark, three stars, a sailboat and a lighthouse.
		constexpr int Correct[] = {1, 2, 0, 2};
		if (Answer!=Correct[static_cast<int>(Object)]) { return EGuess::TryAgain; }
		Imprints |= 1<<static_cast<int>(Object);
		++Generation;
		return EGuess::Earned;
	}

	static constexpr bool InsideSuite(int Number, double X, double Y, double Z)
	{
		// Position of the feet in the guest house frame. A user who lost
		// their key or spawned behind a shut door can always walk out.
		if (Number != 201 && Number != 202 && Number != 301 && Number != 302) { return false; }
		const double H = Z - (Number / 100 - 1) * 4.08;
		const double U = Number % 2 ? -X : X;
		return U > .10 && U < 9.822 && Y > -8.805 && Y < 1.297 && H > -.23 && H < 3.78;
	}

	int Host() const { return Building; }
	int Room() const { return Number; }
	int Held() const { return Building ? Deposit : 0; }
	unsigned Revision() const { return Generation; }
	EPlate Plate() const { return Progress; }
	bool Returned() const { return bRestored; }
	bool Owns(int Address, int Suite) const
	{
		return Building != 0 && Building == Address && Number == Suite;
	}

	template<class Purse>
	EBooking Book(Purse& Books, unsigned Receipt, int Address, int Suite)
	{
		if (Receipt != Generation) { return EBooking::Expired; }
		if (Building) { return EBooking::Busy; }
		if (!ValidHost(Address) || !Offered(Suite)) { return EBooking::Unavailable; }
		if (!Books.Spend(Deposit)) { return EBooking::Insufficient; }
		Building = Address;
		Number = Suite;
		++Generation;
		return EBooking::Accepted;
	}

	template<class Purse>
	bool CheckOut(Purse& Books, unsigned Receipt, int Desk)
	{
		if (Receipt != Generation || !Building || !ValidHost(Desk) || Books.Credits() > 2147483647 - Deposit)
		{
			return false;
		}
		// A case or unfinished plate goes back to the office with the key.
		Building = Number = 0;
		Progress = EPlate::None;
		++Generation;
		Books.Pay(Deposit);
		return true;
	}

	bool Ask(unsigned Receipt, int Address)
	{
		return Advance(Receipt, Address, EPlate::None, EPlate::Looking);
	}
	bool Collect(unsigned Receipt, int Address, int Suite)
	{
		return Owns(Address, Suite) && Advance(Receipt, Address, EPlate::Looking, EPlate::Found);
	}
	bool Develop(unsigned Receipt, int Address)
	{
		return Advance(Receipt, Address, EPlate::Found, EPlate::Developed);
	}
	bool ReturnPrint(unsigned Receipt, int Address)
	{
		if (!Advance(Receipt, Address, EPlate::Developed, EPlate::None)) { return false; }
		bRestored = true;
		return true;
	}

	// The optional receipt uses integers rather than object pointers or
	// component indices. Credits in 'books' already exclude any held deposit.
	template<class Writer>
	void Save(const Writer& Put) const
	{
		Put("version", 1);
		Put("plot", Building);
		Put("room", Number);
		Put("held", Held());
		Put("plate", static_cast<int>(Progress));
		Put("returned", bRestored ? 1 : 0);
		if (Imprints) { Put("stamps", Imprints); }
	}

	template<class Reader>
	bool Restore(const Reader& Read)
	{
		Building = Number = 0;
		Progress = EPlate::None;
		bRestored = false;
		Imprints = 0;
		++Generation;
		int Version, Plot, Suite, Paid, Stage, Done;
		if (!Read("version", Version) || Version != 1 || !Read("plot", Plot) || !Read("room", Suite)
			|| !Read("held", Paid) || !Read("plate", Stage) || !Read("returned", Done)
			|| (Done != 0 && Done != 1) || Stage < 0 || Stage > static_cast<int>(EPlate::Developed)
			|| (Done && Stage) || (!Plot && (Suite || Paid || Stage))
			|| (Plot && (!ValidHost(Plot) || !Offered(Suite) || Paid != Deposit)))
		{
			return false;
		}
		Building = Plot;
		Number = Suite;
		Progress = static_cast<EPlate>(Stage);
		bRestored = Done != 0;
		int Album = 0;
		// A missing or damaged optional collection must never invalidate
		// the key or its deposit from a previous save.
		if (Read("stamps", Album) && Album > 0 && Album <= 15) { Imprints = Album; }
		return true;
	}

private:
	static constexpr int Addresses[] = { 50646, 9840, 10628, 10293, 1620, 6225, 6432, 7134, 7095,
		7178, 7237, 7257, 2148, 7947, 9038, 8656, 8895 };
	int Imprints = 0;
	int Building = 0;
	int Number = 0;
	unsigned Generation = 0;
	EPlate Progress = EPlate::None;
	bool bRestored = false;

	bool Advance(unsigned Receipt, int Address, EPlate Before, EPlate After)
	{
		if (Generation != Receipt || !Building || Address != Building || bRestored || Progress != Before)
		{
			return false;
		}
		Progress = After;
		++Generation;
		return true;
	}
};

