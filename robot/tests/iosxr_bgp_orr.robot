*** Settings ***
Library           ../libraries/iosxr_bgp_orr_keywords.py
Library           OperatingSystem
Suite Setup       Prepare BGP ORR Inputs

*** Variables ***
${VARIABLES_FILE}             ${CURDIR}/../../vars/iosxr_bgp_orr.yml
${TEMPLATE_FILE}              ${CURDIR}/../../templates/iosxr_bgp_orr.j2
${RENDERED_CONFIG_FILE}       ${CURDIR}/../../output/iosxr_bgp_orr.cfg
${SHOW_BGP_SUMMARY_MOCK}      ${CURDIR}/../../mock_outputs/show_bgp_ipv4_unicast_summary.txt
${SHOW_RUN_BGP_MOCK}          ${CURDIR}/../../mock_outputs/show_running_config_router_bgp.txt
${DRY_RUN}                    ${TRUE}
${EXPECTED_NEIGHBOR}          10.10.10.2
${EXPECTED_ORR_GROUP}         CORE-ORR

*** Keywords ***
Prepare BGP ORR Inputs
    Load Variables File    ${VARIABLES_FILE}
    Render BGP ORR Config    ${TEMPLATE_FILE}
    Save Rendered Config    ${RENDERED_CONFIG_FILE}

*** Test Cases ***
Render IOS-XR BGP ORR Configuration
    ${rendered}=    Get Rendered Config
    Should Contain    ${rendered}    router bgp 65000
    Should Contain    ${rendered}    optimal-route-reflection group ${EXPECTED_ORR_GROUP}
    File Should Exist    ${RENDERED_CONFIG_FILE}

Deploy Rendered Config To IOS-XR
    ${host}=        Get Value    device.host
    ${username}=    Get Value    device.username
    ${password}=    Get Value    device.password
    ${port}=        Get Value    device.port
    ${result}=      Apply Config To IOSXR    ${host}    ${username}    ${password}    ${port}    ${DRY_RUN}
    Should Not Be Empty    ${result}

Post-Check BGP Sessions And ORR Group
    ${host}=         Get Value    device.host
    ${username}=     Get Value    device.username
    ${password}=     Get Value    device.password
    ${port}=         Get Value    device.port
    ${bgp_output}=   Run Show Command    ${host}    ${username}    show bgp ipv4 unicast summary    ${password}    ${port}    ${DRY_RUN}    ${SHOW_BGP_SUMMARY_MOCK}
    BGP Neighbor Should Be Established    ${bgp_output}    ${EXPECTED_NEIGHBOR}
    ${run_output}=   Run Show Command    ${host}    ${username}    show running-config router bgp    ${password}    ${port}    ${DRY_RUN}    ${SHOW_RUN_BGP_MOCK}
    ORR Group Should Exist    ${run_output}    ${EXPECTED_ORR_GROUP}
