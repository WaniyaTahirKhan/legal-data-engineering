# Platform and service findings (checked 2026-12-22)

| Component | On a Mac | Notes |
|---|---|---|
| Python, Git | Native | |
| SQL Server | Docker, linux/amd64 | Apple Silicon needs Rosetta; Microsoft does not test or support emulation |
| SSIS | No | Needs Windows. Arm64 Windows is reported unsupported (community report) |
| ADF to local SQL Server | No | Needs a self-hosted integration runtime, which is Windows only |
| Power BI Desktop | No | Windows; supported on Windows on Arm with update KB5065789 |
| ADF and Fabric portals | Browser | Need an Azure subscription / Fabric capacity |

## Free options (not yet confirmed for this account)
- Azure for Students: USD 100 credit for 12 months, no card, full-time university students.
- Fabric trial: 60 days, work or school account; the tenant admin can disable it.
  Start it only when the Fabric phase begins.

## Sources
- https://learn.microsoft.com/en-us/sql/linux/install-upgrade/quickstart-install-docker
- https://developercommunity.visualstudio.com/t/Arm64-support-for-SQL-Server-Integration/10664496
- https://www.microsoft.com/en-us/download/details.aspx?id=39717
- https://learn.microsoft.com/power-bi/fundamentals/desktop-get-the-desktop
- https://learn.microsoft.com/en-us/fabric/fundamentals/fabric-trial
- https://azure.microsoft.com/en-us/pricing/offers/students/
