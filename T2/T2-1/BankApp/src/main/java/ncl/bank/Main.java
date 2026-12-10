package ncl.bank;

public class Main {
	public static void main(String[] args) throws Exception {
		Account account = new Account();
		account.deposit(100);
		AccountOwner owner = new AccountOwner(account);
		Beneficiary beneficiary = new Beneficiary();
		owner.payBeneficiary(beneficiary, 150);
		AuditExporter exporter = new AuditExporter();
		exporter.export(args.length > 0 ? args[0] : "audit.txt");
	}
}
