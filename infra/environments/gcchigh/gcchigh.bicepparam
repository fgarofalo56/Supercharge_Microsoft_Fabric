using '../../main.bicep'

// =============================================================================
// Example: Fabric in GCC High (Azure US Government, usgovvirginia)
// =============================================================================
// EXAMPLE ONLY. Placeholders throughout; nothing here has been deployed or
// tested in Azure Government. Copy it, fill in your own values, and review
// docs/features/fabric-us-government.md first (what GCC High does and does not
// support).
//
// Deploy with the Azure CLI signed in to the US Government cloud:
//   az cloud set --name AzureUSGovernment
//   az login
//   az deployment sub create --location usgovvirginia \
//     --template-file infra/main.bicep \
//     --parameters infra/environments/gcchigh/gcchigh.bicepparam
//
// Private-link DNS zones and endpoint suffixes follow environment().name, so no
// per-zone parameters are needed except the Eventhouse zone (see below).
// =============================================================================

param environment = 'prod'
param location = 'usgovvirginia' // or 'usgovtexas'
param projectPrefix = 'fabricgov'

// Skips what Fabric in GCC High does not support (workspace identity), even
// though complianceFramework = FedRAMP. Azure-resource CMK (Storage) is kept.
param cloudProfile = 'GccHigh'

param fabricCapacitySku = 'F64'

// Placeholder: override at deploy time (CI secret or CLI --parameters).
param fabricAdminEmail = readEnvironmentVariable('FABRIC_ADMIN_EMAIL', 'fabric-admin@example.com')

param complianceFramework = 'FedRAMP'
param enablePrivateEndpoints = true
param logRetentionDays = 1095

// Real-Time Intelligence backing resources. Microsoft Learn documents no
// Azure Data Explorer private DNS zone for Azure US Government, so with
// private endpoints on, enableEventhouse = true needs an explicit zone that
// you have confirmed for your cloud. Left off here.
param enableEventstream = true
param enableEventhouse = false
// param eventhouseKustoPrivateDnsZoneName = '<zone confirmed for your cloud>'

// Not supported in GCC High; forced off by cloudProfile regardless.
param enableWorkspaceIdentity = false

param tags = {
  Environment: 'GccHigh'
  Owner: readEnvironmentVariable('OWNER_TEAM', 'DataPlatformTeam')
}
