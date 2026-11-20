// Install this reviewed Action in the staging Auth0 tenant only.
const audience = "https://api.smartwebadvisors.com/bga";
const dashboardClientId = "yPg2TDLTDZJ9bLoPrli3dZGR298Su3ff";

exports.onExecutePostLogin = async (event, api) => {
  if (event.resource_server?.identifier !== audience || event.client?.client_id !== dashboardClientId) {
    return;
  }

  const workspace = event.user?.app_metadata?.bga_workspace_id;
  if (typeof workspace !== "string" || workspace.length > 128 || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(workspace)) {
    return;
  }

  api.accessToken.setCustomClaim("workspace_id", workspace);
};
