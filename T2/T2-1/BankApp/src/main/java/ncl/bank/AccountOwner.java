package ncl.bank;

public class AccountOwner {
	private Account account;

	public AccountOwner(Account account) {
		this.account = account;
	}

	public void payBeneficiary(Beneficiary b, double amount) {
		boolean success = account.withdraw(amount);
		b.transferStatus(success);
		if (success) {
			b.receive(amount);
		}
	}
	
	
}
