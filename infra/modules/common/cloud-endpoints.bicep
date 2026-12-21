// =============================================================================
// Cloud endpoint map (commercial vs Azure US Government / GCC High)
// =============================================================================
// Imported by modules that need private-link DNS zone names the ARM
// `environment().suffixes` object does not provide:
//
//   import { privateDnsZones } from '../common/cloud-endpoints.bicep'
//   ... privateDnsZones[environment().name].keyVault ...
//
// Storage zones (privatelink.blob/dfs.*) are NOT in this map: use
// `environment().suffixes.storage`. Key Vault URIs use
// `environment().suffixes.keyvaultDns`.
//
// Keys are the values of `environment().name`: AzureCloud, AzureUSGovernment.
// Other clouds (AzureChinaCloud, ...) are deliberately absent so that a
// deployment there fails to compile-resolve rather than silently using
// commercial names.
//
// Sources (Microsoft Learn, "Azure Private Endpoint private DNS zone values",
// https://learn.microsoft.com/azure/private-link/private-endpoint-dns,
// Commercial and Government sections, checked 2026-12-13 and again 2026-12-20
// against the MicrosoftDocs/azure-docs source of that article):
//   eventHubs  Commercial: privatelink.servicebus.windows.net
//              Government: privatelink.servicebus.usgovcloudapi.net
//   keyVault   Commercial: privatelink.vaultcore.azure.net
//              Government: privatelink.vaultcore.usgovcloudapi.net
//   purview    Commercial: privatelink.purview.azure.com
//              Government: privatelink.purview.azure.us
//   kusto      Commercial: privatelink.{regionName}.kusto.windows.net. The zone is
//                          per region, so the value is a format() template whose
//                          {0} is the cluster region (for example eastus2);
//                          fabric-eventhouse.bicep fills it in from its location.
//              Government: NOT DOCUMENTED. The Government section of the Learn
//                          article has no Azure Data Explorer (Microsoft.Kusto)
//                          row. The value is left empty on purpose and must be
//                          supplied by the caller (kustoPrivateDnsZoneName) after
//                          confirming it for your cloud. Do not guess it.
//
// Fabric (privatelink.fabric.microsoft.com) and Azure Monitor
// (privatelink.monitor.azure.com / .azure.us) zones are documented in the same
// article but no module in this repo creates them, so they are not mapped.
// =============================================================================

@export()
@description('Private DNS zone names per cloud, keyed by environment().name. Empty string = not documented for that cloud. kusto is a format() template: {0} is the cluster region.')
var privateDnsZones = {
  AzureCloud: {
    eventHubs: 'privatelink.servicebus.windows.net'
    keyVault: 'privatelink.vaultcore.azure.net'
    purview: 'privatelink.purview.azure.com'
    kusto: 'privatelink.{0}.kusto.windows.net'
  }
  AzureUSGovernment: {
    eventHubs: 'privatelink.servicebus.usgovcloudapi.net'
    keyVault: 'privatelink.vaultcore.usgovcloudapi.net'
    purview: 'privatelink.purview.azure.us'
    kusto: ''
  }
}
