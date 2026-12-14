/* SPDX-License-Identifier: MIT */
#ifndef SHENG_WIFI_AWDL_REQUEST_ROUTE_H
#define SHENG_WIFI_AWDL_REQUEST_ROUTE_H

/* wifip2pd sets the shared P2P options through its infrastructure interface.
 * Only this wire operation is shared; scans, keys and association stay on en0.
 * Both callers must still enforce their original privilege and buffer checks.
 */
static constexpr int kShengSharedAwDlP2pOptions = 389;
static inline bool sheng_awdl_route_shared_options(bool is_awdl,
                                                 bool awdl_enabled,
                                                 bool awdl_handler_ready,
                                                 int request_type) {
    return !is_awdl && awdl_enabled && awdl_handler_ready &&
           request_type == kShengSharedAwDlP2pOptions;
}
#endif
