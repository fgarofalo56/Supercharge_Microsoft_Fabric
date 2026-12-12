// Operator setup guides for demos whose status is "config" or "setup".
// Facts come from each Jumpstart's own source (fabric-platform-monitoring v0.2.3,
// fabric-toolbox monitoring/fabric-cost-analysis), the repo's VA scripts, and Microsoft Learn.
// Checked 2026-12-11. Commands use placeholders only: this repo is public, so never put a
// tenant, subscription, workspace or item id here (setup-guides.spec.ts enforces it).

export interface SetupCode {
    lang: "bash" | "powershell" | "kql" | "sql" | "json" | "python";
    label: string;
    text: string;
}

export interface SetupLink {
    label: string;
    href: string;
}

/** A Fabric item in the demo's workspace, resolved to a deep link at runtime from the catalog. */
export interface SetupOpen {
    label: string;
    type: string;
    name: string;
}

export interface SetupStep {
    id: string;
    title: string;
    body: string[];
    /** Where the step is done (portal page or doc), shown as the first link. */
    where?: SetupLink;
    open?: SetupOpen[];
    links?: SetupLink[];
    code?: SetupCode[];
    /** Calls Fabric REST: a Spark notebook can't do it when tenant-level Private Link is on. */
    laptopOnly?: boolean;
}

export interface SetupGuide {
    slug: string;
    title: string;
    minutes: number;
    summary: string;
    prerequisites: string[];
    steps: SetupStep[];
    verify: SetupStep;
    gotchas: string[];
    sources: SetupLink[];
}

const LEARN = "https://learn.microsoft.com";
const FPM_SRC = "https://github.com/ecotte/fabric-platform-monitoring/tree/v0.2.3";
const FPM_README = "https://github.com/microsoft/fabric-toolbox/blob/main/monitoring/fabric-platform-monitoring/README.md";
const FCA_DEPLOY = "https://github.com/microsoft/fabric-toolbox/blob/main/monitoring/fabric-cost-analysis/Deploy.md";
const REPO = "https://github.com/fgarofalo56/Suppercharge_Microsoft_Fabric";
const VA_SHOWCASE = "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/va/platform-showcase/";
const FABRIC_TENANT_SETTINGS: SetupLink = { label: "Fabric admin portal (Tenant settings)", href: "https://app.fabric.microsoft.com/admin-portal" };

const PRIVATE_LINK_NOTE =
    "If your tenant has tenant-level Private Link on, Spark notebooks that call the Fabric REST API can get 403 (RequestDeniedByInboundPolicy). We have seen both outcomes in one such tenant, so if a step marked 'Run from a laptop' fails in Spark, do it outside Fabric.";

const EVENTSTREAM_PRIVATE_LINK =
    "Under tenant-level Private Link, Learn lists the Eventstream destinations 'Eventhouse (direct ingestion mode)' and 'Custom Endpoint' as not supported. This Jumpstart's eventstream uses them, so expect it to fail in such a tenant until the destination is switched to preprocessing mode. Untested here.";

// ---------------------------------------------------------------- shared FPM steps

/** Service principal, security group, tenant settings and Key Vault: the same for every SP-based FPM Jumpstart. */
function fpmServicePrincipal(): SetupStep[] {
    return [
        {
            id: "sp",
            title: "Create the service principal and put it in a security group",
            body: [
                "The admin APIs only accept a service principal that is in a security group allowed by the tenant settings in the next step.",
                "Give the app no Power BI or Fabric API permissions that need admin consent: if it has any, the admin APIs fail.",
                "The client secret is shown only once. Keep it in a shell variable (as below) until you store it, and never paste it into a file or chat.",
            ],
            where: { label: "Learn: service principals for admin APIs", href: `${LEARN}/fabric/admin/enable-service-principal-admin-apis` },
            code: [
                {
                    lang: "bash",
                    label: "Create the app, service principal and group",
                    text: [
                        'APP_ID=$(az ad app create --display-name "fpm-monitor" --query appId -o tsv)',
                        'az ad sp create --id "$APP_ID"',
                        'az ad group create --display-name "fpm-admin-api-sps" --mail-nickname "fpm-admin-api-sps"',
                        'az ad group member add --group "fpm-admin-api-sps" --member-id "$(az ad sp show --id "$APP_ID" --query id -o tsv)"',
                        "# Create the secret and capture it without printing it",
                        'SP_SECRET=$(az ad app credential reset --id "$APP_ID" --display-name fpm --years 1 --query password -o tsv)',
                    ].join("\n"),
                },
                {
                    lang: "powershell",
                    label: "Same with the Az module",
                    text: [
                        '$app = New-AzADApplication -DisplayName "fpm-monitor"',
                        "$sp = New-AzADServicePrincipal -ApplicationId $app.AppId",
                        '$grp = New-AzADGroup -DisplayName "fpm-admin-api-sps" -MailNickname "fpm-admin-api-sps"',
                        "Add-AzADGroupMember -TargetGroupObjectId $grp.Id -MemberObjectId $sp.Id",
                        "$cred = New-AzADAppCredential -ApplicationId $app.AppId -EndDate (Get-Date).AddYears(1)",
                        "# $cred.SecretText holds the secret: store it in Key Vault (step 3), don't print it",
                    ].join("\n"),
                },
            ],
        },
        {
            id: "tenant-settings",
            title: "Turn on the tenant settings (Fabric admin)",
            body: [
                "In the Fabric admin portal, open Tenant settings and enable these for the security group from step 1 ('Specific security groups'):",
                "Developer settings: 'Service principals can use Fabric APIs'.",
                "Admin API settings: 'Service principals can access read-only admin APIs', 'Enhance admin APIs responses with detailed metadata' and 'Enhance admin APIs responses with DAX and mashup expressions'.",
                "Changes can take about 15 minutes to apply.",
            ],
            where: FABRIC_TENANT_SETTINGS,
            links: [
                { label: "Learn: admin API settings", href: `${LEARN}/fabric/admin/service-admin-portal-admin-api-settings` },
                { label: "Learn: metadata scanning setup", href: `${LEARN}/fabric/admin/metadata-scanning-setup` },
            ],
        },
        {
            id: "key-vault",
            title: "Store the credentials in Key Vault",
            body: [
                "The notebooks read three secrets from Key Vault: tenant id, client id and client secret. You choose the secret names; the setup notebook only stores the names.",
                "Whoever runs the notebooks and pipelines (you, or the pipeline owner) needs 'Key Vault Secrets User' on the vault.",
                "If a policy keeps the vault's public network access off, 'az keyvault secret set' from a laptop fails as well. Write the secrets through Azure Resource Manager instead (the third block), which works while the vault is private, then do the private endpoint step below.",
            ],
            where: { label: "Learn: Key Vault RBAC", href: `${LEARN}/azure/key-vault/general/rbac-guide` },
            code: [
                {
                    lang: "bash",
                    label: "Create the vault, store the secrets, grant read",
                    text: [
                        "az keyvault create -n <kv-name> -g <resource-group> --enable-rbac-authorization true",
                        'az keyvault secret set --vault-name <kv-name> -n fpm-tenant-id --value "$(az account show --query tenantId -o tsv)"',
                        'az keyvault secret set --vault-name <kv-name> -n fpm-client-id --value "$APP_ID"',
                        "# SP_SECRET comes from step 1; if you lost it, read it without echo: read -rs SP_SECRET",
                        'az keyvault secret set --vault-name <kv-name> -n fpm-client-secret --value "$SP_SECRET" > /dev/null; unset SP_SECRET',
                        'az role assignment create --role "Key Vault Secrets User" --assignee <runner-upn> \\',
                        '  --scope "$(az keyvault show -n <kv-name> --query id -o tsv)"',
                    ].join("\n"),
                },
                {
                    lang: "powershell",
                    label: "Same with the Az module",
                    text: [
                        "New-AzKeyVault -Name <kv-name> -ResourceGroupName <resource-group> -Location <region> -EnableRbacAuthorization",
                        "Set-AzKeyVaultSecret -VaultName <kv-name> -Name fpm-tenant-id -SecretValue (ConvertTo-SecureString (Get-AzContext).Tenant.Id -AsPlainText -Force)",
                        "Set-AzKeyVaultSecret -VaultName <kv-name> -Name fpm-client-id -SecretValue (ConvertTo-SecureString $app.AppId -AsPlainText -Force)",
                        'Set-AzKeyVaultSecret -VaultName <kv-name> -Name fpm-client-secret -SecretValue (Read-Host "Client secret" -AsSecureString)',
                        '$kv = Get-AzKeyVault -VaultName <kv-name>',
                        'New-AzRoleAssignment -SignInName <runner-upn> -RoleDefinitionName "Key Vault Secrets User" -Scope $kv.ResourceId',
                    ].join("\n"),
                },
                {
                    lang: "bash",
                    label: "Private vault: write the secrets through Azure Resource Manager",
                    text: [
                        'KV_ID=$(az keyvault show -n <kv-name> --query id -o tsv)',
                        "put_secret() {",
                        '  az rest --method put --url "https://management.azure.com$KV_ID/secrets/$1?api-version=2023-07-01" \\',
                        '    --body "{\\"properties\\":{\\"value\\":\\"$2\\"}}" -o none',
                        "}",
                        'put_secret fpm-tenant-id "$(az account show --query tenantId -o tsv)"',
                        'put_secret fpm-client-id "$APP_ID"',
                        'put_secret fpm-client-secret "$SP_SECRET"; unset SP_SECRET',
                    ].join("\n"),
                },
            ],
        },
        {
            id: "workspace-member",
            title: "Add the service principal to the workspace as Member",
            body: ["Open the Jumpstart workspace > Manage access > Add people or groups, search for the app by name and give it the Member role."],
        },
        {
            id: "kv-private-endpoint",
            title: "Private vault only: add a managed private endpoint to it",
            body: [
                "Skip this if the vault allows public network access. Otherwise the notebooks fail at the first secret read with 'ForbiddenByConnection: Public network access is disabled'.",
                "In the Jumpstart workspace, open Workspace settings > Network security > Managed private endpoints > Create. Use the vault's resource id and the sub-resource 'vault'. The vault's subscription needs the Microsoft.Network resource provider registered.",
                "Then approve the pending connection on the vault (Networking > Private endpoint connections), or use the commands below. The endpoint was ready about two minutes after approval when we tried it.",
                "The first managed private endpoint gives the workspace a managed virtual network. Starter pools aren't available there, so Spark sessions take a few minutes to start.",
            ],
            where: { label: "Learn: managed private endpoints", href: `${LEARN}/fabric/security/security-managed-private-endpoints-create` },
            code: [
                {
                    lang: "bash",
                    label: "Approve the connection on the vault",
                    text: [
                        'KV_ID=$(az keyvault show -n <kv-name> --query id -o tsv)',
                        'PEC=$(az network private-endpoint-connection list --id "$KV_ID" \\',
                        "  --query \"[?properties.privateLinkServiceConnectionState.status=='Pending'].id | [0]\" -o tsv)",
                        'az network private-endpoint-connection approve --id "$PEC" --description "Fabric Jumpstart workspace"',
                    ].join("\n"),
                },
            ],
        },
    ];
}

/** The plain config cell of the Activity Events / Fabric Inventory setup notebooks. */
function fpmSetupNotebook(notebook: string, kqlDb: string): SetupStep {
    return {
        id: "setup-notebook",
        title: `Run '${notebook}' (or set the variable library by hand)`,
        body: [
            `Fill in the config cell and run the notebook. It looks up the '${kqlDb}' KQL database and writes its query and ingestion URIs plus your Key Vault details into the 'Fabric Platform Monitoring' variable library.`,
            "It calls the Fabric REST API through semantic-link-labs. If that is blocked, open the variable library and set the six variables by hand instead: kusto_query_uri and kusto_ingest_uri (from the KQL database page), key_vault_uri, key_vault_tenant_id, key_vault_client_id and key_vault_client_secret (the three secret names).",
            "If you set them by hand, replace both Kusto URIs. As shipped they point at the upstream author's cluster, not your KQL database.",
        ],
        laptopOnly: true,
        open: [
            { label: notebook, type: "Notebook", name: notebook },
            { label: "Variable library", type: "VariableLibrary", name: "Fabric Platform Monitoring" },
            { label: `${kqlDb} KQL database`, type: "KQLDatabase", name: kqlDb },
        ],
        links: [{ label: "Learn: variable libraries", href: `${LEARN}/fabric/cicd/variable-library/variable-library-overview` }],
        code: [
            {
                lang: "python",
                label: "Notebook config cell",
                text: [
                    'key_vault_uri = "https://<kv-name>.vault.azure.net/"',
                    'key_vault_tenant_id = "fpm-tenant-id"        # secret NAMES, not values',
                    'key_vault_client_id = "fpm-client-id"',
                    'key_vault_client_secret = "fpm-client-secret"',
                ].join("\n"),
            },
        ],
    };
}

// ---------------------------------------------------------------------- guides

const guides: SetupGuide[] = [
    {
        slug: "fpm-activity-events",
        title: "Fabric Platform Monitoring: Activity Events",
        minutes: 45,
        summary:
            "Pulls the tenant's activity events from the admin API into an Eventhouse on a schedule. It needs a service principal allowed to call the read-only admin APIs, with its credentials in Key Vault.",
        prerequisites: [
            "Fabric administrator, to change tenant settings.",
            "Rights to create an Entra app registration and a security group.",
            "An Azure subscription for the Key Vault, plus Owner or User Access Administrator on it to grant 'Key Vault Secrets User'.",
            "A capacity of F8 or larger (the upstream README recommends F16).",
            PRIVATE_LINK_NOTE,
        ],
        steps: [
            ...fpmServicePrincipal(),
            fpmSetupNotebook("Activity Events Setup", "Activity Events"),
            {
                id: "schedule",
                title: "Turn on the 'Refresh Activity Events' schedule",
                body: [
                    "The pipeline ships with its schedule off (cron, every 5 minutes). Open it > Schedule > turn it on.",
                    "Parameters: DAILY (default false: pulls the last hour; the update policy deduplicates), specific_date (backfills one day: hour by hour, or in one call when DAILY is true), kusto_db (default 'Activity Events').",
                    "For a light demo cadence, set the DAILY default to true and schedule the pipeline once a day. Each run then loads the whole previous UTC day. To backfill, run it by hand once per day with DAILY true and specific_date set. The API keeps 28 days.",
                ],
                open: [{ label: "Refresh Activity Events", type: "DataPipeline", name: "Refresh Activity Events" }],
            },
        ],
        verify: {
            id: "verify",
            title: "events land in the KQL database",
            body: ["After the first scheduled run, query the 'Activity Events' database. Then open the 'Platform Activities' dashboard."],
            open: [
                { label: "Activity Events KQL database", type: "KQLDatabase", name: "Activity Events" },
                { label: "Platform Activities dashboard", type: "KQLDashboard", name: "Platform Activities" },
            ],
            code: [{ lang: "kql", label: "Row count and latest event", text: "ActivityEvents\n| summarize Events = count(), Latest = max(CreationTime)" }],
        },
        gotchas: [
            "Activity events reach the admin API after a delay, and the API throttles requests per hour. Don't schedule it more often than the 5 minutes it ships with.",
            "The scheduled extractor notebook also calls the admin API from Spark on every run. In a tenant with tenant-level Private Link on (and 'Block Public Internet Access' off), the pipeline ran from Spark and loaded a full day of events (checked 2026-12-11). If yours gets 403 (RequestDeniedByInboundPolicy), setting it up from a laptop won't fix the schedule.",
        ],
        sources: [
            { label: "Jumpstart source: activity-events (v0.2.3)", href: `${FPM_SRC}/activity-events/src` },
            { label: "Fabric Platform Monitoring README", href: FPM_README },
            { label: "Learn: enable service principals for admin APIs", href: `${LEARN}/fabric/admin/enable-service-principal-admin-apis` },
        ],
    },
    {
        slug: "fpm-capacity-events",
        title: "Fabric Platform Monitoring: Capacity Events",
        minutes: 20,
        summary:
            "Streams Capacity overview events (state changes and 30-second usage summaries) into an Eventhouse. No service principal or Key Vault: it needs a capacity admin to add each capacity as a source.",
        prerequisites: [
            "Capacity admin on every capacity you want to monitor. Run the notebook and own the pipeline as that person.",
            "Capacity overview events are in public preview.",
            PRIVATE_LINK_NOTE,
        ],
        steps: [
            {
                id: "update-eventstream",
                title: "Run 'Capacity Events Update Eventstream'",
                body: [
                    "The notebook lists the capacities you can see (skipping SKU PP3) and adds one Capacity overview events source per capacity to the CapacityEvents eventstream, for the Microsoft.Fabric.Capacity.State and Microsoft.Fabric.Capacity.Summary events.",
                    "It installs fabric-deployment-tool and exports and re-imports the eventstream through the Fabric REST API. Under tenant-level Private Link, add the sources by hand instead: open CapacityEvents > Add source > Capacity overview events, once per capacity.",
                ],
                laptopOnly: true,
                open: [
                    { label: "Capacity Events Update Eventstream", type: "Notebook", name: "Capacity Events Update Eventstream" },
                    { label: "CapacityEvents eventstream", type: "Eventstream", name: "CapacityEvents" },
                ],
                links: [{ label: "Learn: capacity overview events", href: `${LEARN}/fabric/real-time-hub/create-streams-fabric-capacity-overview-events` }],
            },
            {
                id: "schedule",
                title: "Optional: schedule the refresh",
                body: ["The 'Capacity Events Update Eventstream' pipeline (daily at 01:00 UTC, off by default) picks up new capacities. Turn it on only if it runs as a capacity admin."],
                open: [{ label: "Pipeline", type: "DataPipeline", name: "Capacity Events Update Eventstream" }],
            },
        ],
        verify: {
            id: "verify",
            title: "summaries arrive every 30 seconds",
            body: ["Query the 'Capacity Utilization' database a few minutes after the eventstream is published, then open the 'Capacity Monitoring' dashboard."],
            open: [
                { label: "Capacity Utilization KQL database", type: "KQLDatabase", name: "Capacity Utilization" },
                { label: "Capacity Monitoring dashboard", type: "KQLDashboard", name: "Capacity Monitoring" },
            ],
            code: [{ lang: "kql", label: "Latest summary per capacity", text: "CapacitySummary\n| summarize Latest = max(['time']) by capacityName" }],
        },
        gotchas: [
            "A paused capacity emits no events, and pausing pushes its smoothed usage into the next window, which shows as a spike.",
            "Events are best effort: expect the occasional duplicate per 30-second window.",
            EVENTSTREAM_PRIVATE_LINK,
        ],
        sources: [
            { label: "Jumpstart source: capacity-events (v0.2.3)", href: `${FPM_SRC}/capacity-events/src` },
            { label: "Learn: capacity overview events", href: `${LEARN}/fabric/real-time-hub/explore-fabric-capacity-overview-events` },
            { label: "Learn: Eventstream and Private Link", href: `${LEARN}/fabric/real-time-intelligence/event-streams/set-up-tenant-workspace-private-links` },
        ],
    },
    {
        slug: "fpm-fabric-inventory",
        title: "Fabric Platform Monitoring: Fabric Inventory",
        minutes: 60,
        summary:
            "Builds a tenant inventory (workspaces, items, refreshables, tenant settings, capacities) with the Scanner and admin APIs. The install also stopped before publishing the 'Platform Monitoring' dashboard and the three refresh pipelines; step 7 publishes them.",
        prerequisites: [
            "Fabric administrator, to change tenant settings.",
            "Rights to create an Entra app registration and a security group.",
            "An Azure subscription for the Key Vault.",
            "A laptop with Python, git and az login, for the repair script in this repo.",
            PRIVATE_LINK_NOTE,
        ],
        steps: [
            ...fpmServicePrincipal(),
            fpmSetupNotebook("Fabric Inventory Setup", "Platform Inventory"),
            {
                id: "repair",
                title: "Publish the missing dashboard and pipelines",
                body: [
                    "The upstream dashboard and pipelines refer to items by their source-repo logical ids, and the dashboard's 'Activity Events' source points at the author's workspace, so the publish failed.",
                    "This repo's repair script clones fabric-platform-monitoring v0.2.3, swaps in the real ids of the deployed notebooks and KQL databases, and publishes 'Platform Monitoring' plus 'Refresh Inventory', 'Refresh Refreshables' and 'Refresh Scanner API'.",
                    "The dashboard's 'Activity Events' tiles bind to the Activity Events Jumpstart's database when that workspace exists; otherwise the script drops the tiles that read it. It is a dry run until you add --apply.",
                    "It also sets the default time range to 7 days and patches 'Monitoring Extraction Inventory', whose tenant-settings and apps loads break with current semantic-link-labs versions and leave the Tenant Settings tiles and the Apps table empty. If the pipelines ran before the patch, run 'Refresh Inventory' once more. Existing pipelines and their schedules are left alone.",
                ],
                laptopOnly: true,
                links: [{ label: "Repair script", href: `${REPO}/blob/main/scripts/demo_deploy/extras/fpm_inventory_repair.py` }],
                code: [
                    {
                        lang: "bash",
                        label: "From a clone of this repo",
                        text: [
                            "az login",
                            "python -m scripts.demo_deploy.extras.fpm_inventory_repair          # dry run: shows what it will publish",
                            "python -m scripts.demo_deploy.extras.fpm_inventory_repair --apply",
                        ].join("\n"),
                    },
                ],
            },
            {
                id: "schedule",
                title: "Turn on the three pipeline schedules",
                body: [
                    "'Refresh Inventory' runs 'Monitoring Extraction Inventory' (upstream ships 120 minutes; the README suggests 30).",
                    "'Refresh Refreshables' runs 'Monitoring Extraction Refreshables' every 5 minutes.",
                    "'Refresh Scanner API' runs 'Monitoring Extraction Scanner' every 120 minutes.",
                    "Set each schedule in the pipeline's Schedule pane; the repair script leaves them off.",
                    "Each run starts its own Spark session, which takes a few minutes without starter pools. On a small capacity, a 5-minute schedule keeps a session busy almost all the time. For a demo, Inventory and Scanner once a day plus Refreshables every 2 hours is enough.",
                ],
                open: [
                    { label: "Refresh Inventory", type: "DataPipeline", name: "Refresh Inventory" },
                    { label: "Refresh Refreshables", type: "DataPipeline", name: "Refresh Refreshables" },
                    { label: "Refresh Scanner API", type: "DataPipeline", name: "Refresh Scanner API" },
                ],
            },
        ],
        verify: {
            id: "verify",
            title: "the inventory tables fill",
            body: ["After the first runs, query 'Platform Inventory'. ItemsHistory, TenantSettingsHistory, CapacitiesHistory and RefreshablesRaw should all have rows. Then open the dashboard."],
            open: [
                { label: "Platform Inventory KQL database", type: "KQLDatabase", name: "Platform Inventory" },
                { label: "Platform Monitoring dashboard", type: "KQLDashboard", name: "Platform Monitoring" },
            ],
            code: [{ lang: "kql", label: "Latest scan", text: "Workspaces\n| summarize Workspaces = dcount(id), LastScan = max(scanTime)" }],
        },
        gotchas: [
            "The Scanner runs 15 parallel batches of 100 workspaces. The Scanner API has hourly and concurrency limits, so a large tenant can see 429 responses.",
            "Gateways and connections come from non-admin APIs: the service principal only sees the ones it has rights on.",
            "The extractor notebooks call the admin APIs from Spark on every run. In a tenant with tenant-level Private Link on (and 'Block Public Internet Access' off), all three pipelines ran from Spark and filled the database (checked 2026-12-11).",
        ],
        sources: [
            { label: "Jumpstart source: fabric-inventory (v0.2.3)", href: `${FPM_SRC}/fabric-inventory/src` },
            { label: "Fabric Platform Monitoring README", href: FPM_README },
            { label: "Learn: metadata scanning setup", href: `${LEARN}/fabric/admin/metadata-scanning-setup` },
        ],
    },
    {
        slug: "fpm-gateway-monitoring",
        title: "Fabric Platform Monitoring: Gateway Monitoring",
        minutes: 60,
        summary:
            "On-premises data gateways send heartbeats and query reports to two eventstreams through a PowerShell agent on each gateway host. Needs a service principal that is admin on each gateway, plus a config file per host.",
        prerequisites: [
            "An on-premises data gateway. VNet gateways aren't supported.",
            "PowerShell 7 or later on every gateway host, and admin rights there.",
            "The service principal from the steps below must be Admin on each gateway.",
            PRIVATE_LINK_NOTE,
        ],
        steps: [
            ...fpmServicePrincipal().filter((s) => s.id !== "key-vault" && s.id !== "kv-private-endpoint"),
            {
                id: "gateway-admin",
                title: "Make the service principal Admin on each gateway",
                body: ["Fabric > Settings > Manage connections and gateways > select the gateway > Manage users > add the app with the Admin role."],
                where: { label: "Learn: gateway security roles", href: `${LEARN}/data-integration/gateway/manage-security-roles` },
            },
            {
                id: "setup-notebook",
                title: "Run 'Gateway Monitoring Setup' to build config.json",
                body: [
                    "Set the cell: HeartbeatEnable = True, HeartbeatInterval = 1, ReportSendInterval = 5, ReportRetention = 10, TenatId (sic) = your tenant id, AppId = the app id. Run it.",
                    "It reads the custom-endpoint connection strings of the GatewayMonitoringHeartbeat and GatewayMonitoringReports eventstreams through the Fabric REST API, so under tenant-level Private Link run it from a laptop, or copy each eventstream's Custom endpoint connection string by hand.",
                    "Download config.json from the notebook's Built-in resources. It contains Event Hub keys: treat it as a secret.",
                    "Rename the key ServicePrincipal.TennatId to ServicePrincipal.TenantId: the PowerShell module reads TenantId.",
                ],
                laptopOnly: true,
                open: [
                    { label: "Gateway Monitoring Setup", type: "Notebook", name: "Gateway Monitoring Setup" },
                    { label: "Heartbeat eventstream", type: "Eventstream", name: "GatewayMonitoringHeartbeat" },
                    { label: "Reports eventstream", type: "Eventstream", name: "GatewayMonitoringReports" },
                ],
            },
            {
                id: "gateway-host",
                title: "Install the agent on each gateway host",
                body: [
                    "Copy the gateway/PowerShellScript folder from fabric-toolbox to the host, put config.json at .\\configs\\Config.json, and run Setup-UpdateConfiguration.ps1.",
                    "It offers to install Az.Accounts, Az.Storage, DataGateway and MicrosoftPowerBIMgmt, detects the gateway id from the report logs, and asks for the client secret, which it stores encrypted for that machine only (DPAPI, LocalMachine).",
                    "Then schedule Run-GatewayHeartbeat, Run-UploadGatewayLogs and the weekly Get-DataGatewayInfo with the TaskSchedulers templates.",
                ],
                where: { label: "fabric-toolbox: gateway scripts", href: "https://github.com/microsoft/fabric-toolbox/tree/main/monitoring/fabric-platform-monitoring/gateway" },
                code: [
                    {
                        lang: "powershell",
                        label: "On the gateway host (PowerShell 7, as admin)",
                        text: [
                            "Set-Location <path>\\PowerShellScript",
                            "New-Item -ItemType Directory -Force .\\configs | Out-Null",
                            "Copy-Item <download-path>\\config.json .\\configs\\Config.json",
                            ".\\Setup-UpdateConfiguration.ps1   # prompts for the client secret (masked)",
                        ].join("\n"),
                    },
                ],
            },
            {
                id: "model",
                title: "Point the report's semantic model at your KQL database",
                body: [
                    "The 'Gateway Monitoring' semantic model has KustoURL set to the author's cluster. In the model's settings > Parameters, set KustoURL to the query URI of the 'Gateway Monitoring' KQL database (KustoDB stays 'Gateway Monitoring'), then refresh.",
                ],
                open: [
                    { label: "Gateway Monitoring model", type: "SemanticModel", name: "Gateway Monitoring" },
                    { label: "Gateway Monitoring KQL database", type: "KQLDatabase", name: "Gateway Monitoring" },
                ],
            },
        ],
        verify: {
            id: "verify",
            title: "heartbeats arrive",
            body: ["Within a few minutes of scheduling the heartbeat task, query the 'Gateway Monitoring' database. QueryExecutionReport and GatewayNodeInfoRaw fill after the log upload and weekly info tasks run."],
            open: [
                { label: "Gateway Monitoring KQL database", type: "KQLDatabase", name: "Gateway Monitoring" },
                { label: "Gateway Monitoring report", type: "Report", name: "Gateway Monitoring" },
            ],
            code: [{ lang: "kql", label: "Latest heartbeat", text: "GatewaysHeartbeat\n| summarize Latest = max(ingestion_time())" }],
        },
        gotchas: [
            "The custom endpoint is an Event Hub, so each gateway host needs outbound access to it.",
            "The upstream README calls the notebook 'Gateway Config'. In this install it is 'Gateway Monitoring Setup'.",
            "The setup cell uses os.environ without importing os. Add 'import os' if it fails.",
            EVENTSTREAM_PRIVATE_LINK,
        ],
        sources: [
            { label: "Jumpstart source: gateway-monitoring (v0.2.3)", href: `${FPM_SRC}/gateway-monitoring/src` },
            { label: "Fabric Platform Monitoring README", href: FPM_README },
            { label: "Learn: gateway security roles", href: `${LEARN}/data-integration/gateway/manage-security-roles` },
        ],
    },
    {
        slug: "fpm-workspace-item-events",
        title: "Fabric Platform Monitoring: Workspace Item Events",
        minutes: 15,
        summary:
            "Streams item create, update and delete events for the whole tenant into an Eventhouse. There's no setup notebook: a tenant-level admin has to activate the eventstream's tenant-scope source.",
        prerequisites: [
            "To subscribe at tenant scope: Learn's connector page says Fabric tenant admin, and its subscribe-permission page says Global Administrator. Try a Fabric admin first.",
            PRIVATE_LINK_NOTE,
        ],
        steps: [
            {
                id: "activate",
                title: "Activate the tenant-scope source",
                body: [
                    "Open WorkspaceItemEventsStream. Its 'Fabric workspace item events' source is set to 'Across this tenant'. As a tenant admin, open the source, re-save it if it shows an error, and publish the eventstream.",
                    "Check that the destination writing to the 'Workspace Items Events' database is healthy.",
                ],
                open: [
                    { label: "WorkspaceItemEventsStream", type: "Eventstream", name: "WorkspaceItemEventsStream" },
                    { label: "Workspace Items Events KQL database", type: "KQLDatabase", name: "Workspace Items Events" },
                ],
                links: [
                    { label: "Learn: workspace item events", href: `${LEARN}/fabric/real-time-hub/create-streams-fabric-workspace-item-events` },
                    { label: "Learn: subscribe permissions", href: `${LEARN}/fabric/real-time-hub/fabric-events-subscribe-permission` },
                ],
            },
        ],
        verify: {
            id: "verify",
            title: "a test item shows up",
            body: ["Create a throwaway lakehouse in any workspace, wait a minute, then query the database."],
            code: [{ lang: "kql", label: "Latest item events", text: "WorkspaceItemsEvents\n| take 10" }],
        },
        gotchas: [
            "Power BI items (semantic models, reports, paginated reports, apps, dashboards, Dataflow Gen1) emit no workspace item events.",
            EVENTSTREAM_PRIVATE_LINK,
        ],
        sources: [
            { label: "Jumpstart source: workspace-item-events (v0.2.3)", href: `${FPM_SRC}/workspace-item-events/src` },
            { label: "Fabric Platform Monitoring README", href: FPM_README },
        ],
    },
    {
        slug: "fabric-cost-analysis",
        title: "Fabric Cost Analysis",
        minutes: 45,
        summary:
            "FCA reads Azure Cost Management FOCUS exports. Create a daily FOCUS export to an ADLS Gen2 account, add a OneLake shortcut named focuscost in the FCA lakehouse, then run 'Load FCA E2E'. Data can take up to 24 hours to appear after the first export.",
        prerequisites: [
            "Cost Management Contributor on the export scope (subscription, resource group or billing scope; FOCUS isn't supported at management-group scope).",
            "Rights to create a storage account, and to grant yourself 'Storage Blob Data Contributor' on it.",
            "FCA_Core_SM and FCA_Core_Report already exist in the workspace. If they don't, run '00_Deploy_FCA' first: it downloads the solution from GitHub and calls the Fabric REST API, so it needs internet egress and won't run under tenant-level Private Link.",
        ],
        steps: [
            {
                id: "storage",
                title: "Create an ADLS Gen2 storage account",
                body: ["Hierarchical namespace must be on. The person who creates the shortcut needs 'Storage Blob Data Contributor' on the account."],
                code: [
                    {
                        lang: "bash",
                        label: "Storage account plus role",
                        text: [
                            "az storage account create -n <storage-name> -g <resource-group> -l <region> --sku Standard_LRS --kind StorageV2 --hns true",
                            'az role assignment create --role "Storage Blob Data Contributor" --assignee <your-upn> \\',
                            '  --scope "$(az storage account show -n <storage-name> -g <resource-group> --query id -o tsv)"',
                        ].join("\n"),
                    },
                    {
                        lang: "powershell",
                        label: "Same with the Az module",
                        text: [
                            "$sa = New-AzStorageAccount -Name <storage-name> -ResourceGroupName <resource-group> -Location <region> -SkuName Standard_LRS -Kind StorageV2 -EnableHierarchicalNamespace $true",
                            'New-AzRoleAssignment -SignInName <your-upn> -RoleDefinitionName "Storage Blob Data Contributor" -Scope $sa.Id',
                        ].join("\n"),
                    },
                ],
            },
            {
                id: "export",
                title: "Create the FOCUS export",
                body: [
                    "Azure portal > Cost Management > choose the scope > Exports > + Create.",
                    "Basics: template 'Cost and usage (FOCUS)'. Datasets: export prefix 'fca'.",
                    "Destination: Azure blob storage, your storage account, container 'fca', directory 'fca', format Parquet, compression Snappy, Overwrite data on.",
                    "Create, then select Run now. To load history, rerun the export for earlier months (up to 13).",
                ],
                where: { label: "Azure portal: Cost Management exports", href: "https://portal.azure.com/#view/Microsoft_Azure_CostManagement/Menu/~/exports" },
                links: [{ label: "Learn: create exports", href: `${LEARN}/azure/cost-management-billing/costs/tutorial-improved-exports` }],
            },
            {
                id: "shortcut",
                title: "Add the focuscost shortcut to the FCA lakehouse",
                body: [
                    "Open the FCA lakehouse > Files > ... > New shortcut > Azure Data Lake Storage Gen2.",
                    "URL: the storage account's Data Lake Storage endpoint (https://<storage-name>.dfs.core.windows.net). New connection, authentication 'Organizational account'.",
                    "Browse into container 'fca' and select the export's folder, 'fca-focus-cost'. Check the hierarchy: the YYYYMMDD-YYYYMMDD folders must sit below it.",
                    "Rename the shortcut to exactly focuscost. 01_Load_Focus reads Files/focuscost.",
                ],
                open: [{ label: "FCA lakehouse", type: "Lakehouse", name: "FCA" }],
                links: [{ label: "Learn: ADLS Gen2 shortcuts", href: `${LEARN}/fabric/onelake/create-adls-shortcut` }],
            },
            {
                id: "load",
                title: "Run 'Load FCA E2E', then schedule it",
                body: [
                    "Run the pipeline once. FromMonth and ToMonth set the window: the defaults are -6 and 0.",
                    "Then schedule it daily with FromMonth = -1 and ToMonth = 0, so last month's late updates are picked up. The Load Quota and Load Reservations activities ship inactive; turn them on only if you need them.",
                ],
                open: [{ label: "Load FCA E2E", type: "DataPipeline", name: "Load FCA E2E" }],
            },
        ],
        verify: {
            id: "verify",
            title: "cost rows are loaded",
            body: ["On the FCA lakehouse's SQL analytics endpoint, count rows by billing period, then open the report. If the report errors, refresh the SQL endpoint metadata and then the semantic model."],
            open: [
                { label: "FCA lakehouse", type: "Lakehouse", name: "FCA" },
                { label: "FCA report", type: "Report", name: "FCA_Core_Report" },
            ],
            code: [{ lang: "sql", label: "Rows per billing period", text: "SELECT BillingPeriodStart, COUNT(*) AS rows_loaded\nFROM focus\nGROUP BY BillingPeriodStart\nORDER BY BillingPeriodStart;" }],
        },
        gotchas: [
            "A new export can take up to 24 hours to land in storage.",
            "Rerunning '00_Deploy_FCA' to upgrade overwrites items with the same names. Run it as the user who first deployed FCA.",
            "'02_Create_DataAgent' (optional) adds a data agent over the FCA model.",
        ],
        sources: [
            { label: "FCA Deploy.md (fabric-toolbox)", href: FCA_DEPLOY },
            { label: "Learn: Cost Management exports", href: `${LEARN}/azure/cost-management-billing/costs/tutorial-improved-exports` },
            { label: "Learn: ADLS Gen2 shortcuts", href: `${LEARN}/fabric/onelake/create-adls-shortcut` },
        ],
    },
    {
        slug: "va-knowledge-graph",
        title: "VA Knowledge Graph",
        minutes: 15,
        summary:
            "The va_mission_ontology ontology is deployed. Before presenting, make sure its graph is materialized and fresh, and preview an entity so the canvas opens quickly.",
        prerequisites: [
            "The VA gold lakehouses are deployed (VA - Health Access, VA - Benefits, VA - Enterprise, VA - Memorial).",
            "Tenant settings 'Users can create Fabric items' and 'Users can create Ontology (preview) items' are on.",
        ],
        steps: [
            {
                id: "deploy",
                title: "Only if the ontology is missing: deploy it",
                body: ["The script is a dry run until you add --apply. If the service rejects cross-workspace bindings, it retries with only the VA - Health Access bindings."],
                laptopOnly: true,
                links: [{ label: "Platform showcase doc", href: VA_SHOWCASE }],
                code: [
                    {
                        lang: "bash",
                        label: "From a clone of this repo",
                        text: ["az login", "python -m scripts.va_platform.deploy_ontology            # dry run", "python -m scripts.va_platform.deploy_ontology --apply"].join("\n"),
                    },
                ],
            },
            {
                id: "refresh",
                title: "Refresh the graph",
                body: [
                    "The graph doesn't see new gold rows until it is refreshed. In the workspace, find the graph model that belongs to the ontology > ... > Schedule > Refresh now. Wait for it to finish.",
                ],
                where: { label: "Learn: refresh the graph model", href: `${LEARN}/fabric/iq/ontology/old-experience/how-to-view-entity-type-details#refresh-the-graph-model` },
            },
            {
                id: "preview",
                title: "Preview entities before the audience arrives",
                body: ["Open va_mission_ontology, check the six entity types and two relationships, and preview a Facility and a ProcessingCenter so both open quickly during the demo."],
                open: [{ label: "va_mission_ontology", type: "Ontology", name: "va_mission_ontology" }],
            },
        ],
        verify: {
            id: "verify",
            title: "the ontology agent answers",
            body: ["From the ontology's ribbon, ask its agent a relationship question, for example which facilities belong to Network 14. It should answer from the bound gold data."],
        },
        gotchas: [
            "The ontology uses the JSON ('old experience') format because REST creation still accepts it. That experience retires on 2027-01-31; regenerate the definition in TMDL before then.",
            "Every graph refresh is a full refresh and uses capacity. Batch refreshes rather than refreshing after each change.",
        ],
        sources: [
            { label: "Platform showcase: VA knowledge graph", href: VA_SHOWCASE },
            { label: "deploy_ontology.py", href: `${REPO}/blob/main/scripts/va_platform/deploy_ontology.py` },
            { label: "Learn: ontology tenant settings", href: `${LEARN}/fabric/iq/ontology/overview-tenant-settings` },
        ],
    },
    {
        slug: "va-fine-grained-security",
        title: "Fine-Grained Security",
        minutes: 20,
        summary:
            "The OneLake security roles NetworkAnalystsN14 (rows limited to Network 14) and CareCoordinatorsNoCost (cost columns hidden) exist on VA - Health Access lh_gold with no members. Add a test user so you can show enforcement.",
        prerequisites: [
            "Admin or Member on VA - Health Access, to manage roles.",
            "A test user who is NOT Admin, Member or Contributor on the workspace: those roles bypass OneLake security.",
        ],
        steps: [
            {
                id: "viewer",
                title: "Give the test user Viewer access",
                body: ["Workspace > Manage access > add the test user as Viewer. Viewers see no lakehouse data except through OneLake security roles."],
                links: [{ label: "Learn: OneLake data security", href: `${LEARN}/fabric/onelake/security/get-started-security` }],
            },
            {
                id: "members",
                title: "Add the test user to one or both roles",
                body: [
                    "Run the governance script with --member. It reads the existing roles, keeps DefaultReader and every other role unchanged, validates the change with a dry run on the service, then applies it.",
                    "Or in the portal: lh_gold > Manage OneLake security > select the role > Members in role > Add members.",
                    "Make sure the test user isn't also covered by DefaultReader (users with ReadAll); otherwise they still see everything.",
                ],
                laptopOnly: true,
                open: [{ label: "lh_gold (roles)", type: "Lakehouse", name: "lh_gold" }],
                links: [{ label: "Learn: manage OneLake security roles", href: `${LEARN}/fabric/onelake/security/create-manage-roles` }],
                code: [
                    {
                        lang: "bash",
                        label: "From a clone of this repo",
                        text: [
                            "az login",
                            "python -m scripts.va_platform.governance --member <test-user-upn>            # dry run",
                            "python -m scripts.va_platform.governance --apply --member <test-user-upn>",
                        ].join("\n"),
                    },
                ],
            },
            {
                id: "sql-mode",
                title: "Put the SQL analytics endpoint in user's identity mode",
                body: ["So that T-SQL queries are filtered per user, set lh_gold's SQL analytics endpoint to user's identity mode (OneLake security)."],
                where: { label: "Learn: SQL endpoint and OneLake security", href: `${LEARN}/fabric/onelake/security/sql-analytics-endpoint-onelake-security` },
            },
        ],
        verify: {
            id: "verify",
            title: "the test user sees only their slice",
            body: [
                "Signed in as the test user, query the SQL analytics endpoint. A NetworkAnalystsN14 member sees only Network 14. A CareCoordinatorsNoCost member gets an error when selecting total_episode_cost or cost_per_episode.",
                "As a workspace admin you can also use 'View as role' in Manage OneLake security.",
            ],
            code: [
                { lang: "sql", label: "Row filter (NetworkAnalystsN14)", text: "SELECT DISTINCT network_id\nFROM dbo.gold_va_access_network_summary;" },
                { lang: "sql", label: "Column filter (CareCoordinatorsNoCost)", text: "SELECT TOP 5 total_episode_cost\nFROM dbo.gold_va_ccare_referral_kpis;   -- expected: permission error" },
            ],
        },
        gotchas: [
            "Role changes apply as soon as you save, but the SQL endpoint can take a few minutes to sync.",
            "The data access roles API replaces the whole role set. Use the script, which merges, rather than a raw PUT.",
        ],
        sources: [
            { label: "Platform showcase: OneLake security", href: VA_SHOWCASE },
            { label: "governance.py", href: `${REPO}/blob/main/scripts/va_platform/governance.py` },
            { label: "Learn: how OneLake security controls access", href: `${LEARN}/fabric/onelake/security/data-access-control-model` },
        ],
    },
];

export const setupGuides: Record<string, SetupGuide> = Object.fromEntries(guides.map((g) => [g.slug, g]));

export function getSetupGuide(slug: string): SetupGuide | undefined {
    return setupGuides[slug];
}

/** Ids of every checkable step in a guide, verify included. */
export function guideStepIds(guide: SetupGuide): string[] {
    return [...guide.steps, guide.verify].map((s) => s.id);
}
