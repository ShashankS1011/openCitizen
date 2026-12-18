#pragma once

// Signed work, the active slip, purchases and the prints in your book
// survive a save. Quoted prices and parcels on the counter expire.
struct FSpaceArcadeCard
{
	enum class EStep { None, Issued, Calibrated, Signed, Member };
	enum class EProof { Stale, Wrong, Fresh, Filed };
	enum class EBag { Locked, Collect, Exchange };
	static constexpr int Uptown = 6422;
	static constexpr int Hotel = 6432;
	static constexpr int Shops = 6;
	EStep Step() const { return Stage; }
	unsigned Revision() const { return Version; }
	unsigned Session() const { return Epoch; }
	bool Bought(int Shop) const { return Valid(Shop) && (History & (1<<Shop))!=0; }
	int Purchases() const { return History; }
	bool IsMember() const { return Stage==EStep::Member; }
	bool Active() const { return Stage!=EStep::None && Stage!=EStep::Member; }
	bool Any() const { return History!=0 || Prints!=0 || Stage!=EStep::None; }
	static bool Valid(int Shop) { return Shop>=0 && Shop<Shops; }

	bool Printed(int Shop) const { return Valid(Shop) && (Prints & (1<<Shop))!=0; }
	int Album() const { return Prints; }
	int Plates() const
	{
		int Count=0;
		for (int I=0;I<Shops;++I) { Count+=Printed(I) ? 1 : 0; }
		return Count;
	}
	EProof Print(int Shop,int Die,unsigned Serial)
	{
		// The matching punch is identified on the object itself. An
		// incorrect selection only spoils that impression.
		constexpr int Match[Shops]={1,2,0,2,0,1};
		if (Serial!=Version || !Valid(Shop) || Die<0 || Die>2) { return EProof::Stale; }
		if (Printed(Shop)) { return EProof::Filed; }
		if (Match[Shop]!=Die) { return EProof::Wrong; }
		Prints|=1<<Shop;
		++Version;
		return EProof::Fresh;
	}

	// One existing hotel locker serves both ends of the route. The
	// last bag remains collectible without a lease or a membership.
	EBag Luggage(int Address,unsigned Serial,bool HasBag) const
	{
		if (Address!=Hotel || Serial!=Version) { return EBag::Locked; }
		return IsMember() ? EBag::Exchange : HasBag ? EBag::Collect : EBag::Locked;
	}
	int Discount(bool HasKey) const { return IsMember() ? 15 : HasKey ? 10 : 0; }
	int Price(int Retail,bool HasKey) const
	{
		if (Retail<=0 || Retail>100000) { return 0; }
		return (Retail*(100-Discount(HasKey))+99)/100;
	}
	bool Accept(int Plot,unsigned Serial)
	{
		return Next(Plot,Uptown,Serial,EStep::None,EStep::Issued);
	}
	bool Set(int Plot,unsigned Serial)
	{
		return Next(Plot,Uptown,Serial,EStep::Issued,EStep::Calibrated);
	}
	bool Collect(int Plot,unsigned Serial)
	{
		return Next(Plot,Uptown,Serial,EStep::Calibrated,EStep::Signed);
	}
	bool Deliver(int Desk,unsigned Serial)
	{
		return Next(Desk,Hotel,Serial,EStep::Signed,EStep::Member);
	}
	bool Cancel(int Plot,unsigned Serial)
	{
		return Active() && Next(Plot,Uptown,Serial,Stage,EStep::None);
	}
	void Record(int Shop)
	{
		if (!Valid(Shop)) { return; }
		History|=1<<Shop;
		++Version;
	}

	template<class Write>
	void Save(Write Field) const
	{
		if (!Any()) { return; }
		Field("schema",1);
		Field("house_time",static_cast<int>(Stage));
		Field("shops",History);
		if (Prints) { Field("makers_book",Prints); }
	}
	template<class Read>
	void Restore(Read Field)
	{
		// Revoke live pickup offers and stale dialogue callbacks even
		// when a save is loaded in place from the same station.
		++Epoch;
		++Version;
		Stage=EStep::None;
		History=0;
		Prints=0;
		int Schema=0,Progress=0,Receipts=0;
		if (!Field("schema",Schema) || Schema!=1 || !Field("house_time",Progress)
			|| Progress<0 || Progress>static_cast<int>(EStep::Member) || !Field("shops",Receipts)
			|| Receipts<0 || Receipts>=(1<<Shops)) { return; }
		Stage=static_cast<EStep>(Progress);
		History=Receipts;
		int Archive=0;
		if (Field("makers_book",Archive) && Archive>0 && Archive<(1<<Shops))
		{
			Prints=Archive;
		}
	}

private:
	bool Next(int Address,int Expected,unsigned Serial,EStep From,EStep To)
	{
		if (Expected!=Address || Version!=Serial || Stage!=From) { return false; }
		Stage=To;
		++Version;
		return true;
	}
	unsigned Version=0;
	unsigned Epoch=0;
	EStep Stage=EStep::None;
	int History=0;
	int Prints=0;
};
