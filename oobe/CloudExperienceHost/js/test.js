

(function () {
    "use strict";
    var bridge;

    function getQueryStringValue(name, queryString)
    {
        var value = null;
        name = name.replace(/[\[]/, "\\\[").replace(/[\]]/, "\\\]");
        var regex = new RegExp("[\\?&]" + name + "=([^&#]*)");
        var queryStringValues = regex.exec(queryString);
        if (queryStringValues) {
            value = queryStringValues[1];
        }
        return value;
    }

    WinJS.UI.Pages.define("/views/test.html", {
        init: function(element, options) {
            bridge = new CloudExperienceHost.Bridge();
            return uiHelpers.LoadCssPromise(document.head, "..", bridge);
        },
        error: function (e) {
            bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.abort);
        },
        ready: function (element, options) {
            _testRetailInfoSetterBtn.focus();

            _testRetailInfoSetterBtn.addEventListener("click", function () {
                bridge.invoke("RetailDemo.Internal.RetailInfoSetter.setStringAsync", "MagicalAccessCode", "WINTHRESH").done(
                    function () {
                        _getRetailInfoSetterResult.innerText = ":)";
                    }, function () {
                        _getRetailInfoSetterResult.innerText = ":(";
                    }
                );
            });

            _testCreateMSABtn.addEventListener("click", function () {
                _createMSAResult.innerText = "Creating MSA";
                _testCreateMSABtn.disabled = true;
                bridge.invoke("CloudExperienceHost.MSA.encryptUserData", _createMSAPassword.value).done(function (encryptedPassword) {
                    bridge.invoke("CloudExperienceHost.MSA.createConnectedAccount", _createMSAUserName.value, encryptedPassword, "", "", "", "", "").done(function () {
                        _createMSAResult.innerText = "Create MSA Succeeded";
                        _testCreateMSABtn.disabled = false;
                    }, function (e) {
                        _createMSAResult.innerText = "Create MSA Failed " + e.description;
                        _testCreateMSABtn.disabled = false;
                    });
                }, function (e) {
                    _createMSAResult.innerText = "encryptUserData Failed " + e.description;
                    _testCreateMSABtn.disabled = false;
                });
            });

            _testConnectMSABtn.addEventListener("click", function () {
                _connectMSAResult.innerText = "Connecting MSA";
                _testConnectMSABtn.disabled = true;
                bridge.invoke("CloudExperienceHost.MSA.encryptUserData", _createMSAPassword.value).done(function (encryptedMSAPassword) {
                    bridge.invoke("CloudExperienceHost.MSA.encryptUserData", _connectMSALocalPassword.value).done(function (encryptedLocalPassword) {
                        bridge.invoke("CloudExperienceHost.MSA.connectAccount", encryptedLocalPassword, _createMSAUserName.value, encryptedMSAPassword, "", "", "", "", "").done(function () {
                            _connectMSAResult.innerText = "Connect MSA Succeeded";
                            _testConnectMSABtn.disabled = false;
                        }, function (e) {
                            _connectMSAResult.innerText = "Connect MSA Failed " + e.description;
                            _testConnectMSABtn.disabled = false;
                        });
                    }, function (e) {
                        _connectMSAResult.innerText = "encryptUserData Failed on local password " + e.description;
                        _testConnectMSABtn.disabled = false;
                    });
                }, function (e) {
                    _connectMSAResult.innerText = "encryptUserData Failed on MSA password " + e.description;
                    _testConnectMSABtn.disabled = false;
                });
            });

            _createNgcBtn.addEventListener("click", function () {
                bridge.invoke("CloudExperienceHost.MSA.createUserIdKey", false).done(function () {
                    _createNgcResult.innerText = "Done";
                }, function (e) {
                    _createNgcResult.innerText = e.description;
                });
            });

            _resetNgcBtn.addEventListener("click", function () {
                bridge.invoke("CloudExperienceHost.MSA.resetUserIdKey", true).done(function () {
                   _resetNgcResult.innerText = "Done";
                }, function (e) {
                    _resetNgcResult.innerText = e.description;
                });
            });

            _testGetContextBtn.addEventListener("click", function () {
                bridge.invoke("CloudExperienceHost.getContext").done(function (result) {
                    _getContextResult.innerText = JSON.stringify(result);
                }, function (e) {
                    _getContextResult.innerText = JSON.stringify(e);
                });
            });

            _fireTestEventBtn.addEventListener("click", function () {
                bridge.fireEvent("TestEvent", "TestData");
            });

            _invokeASyncMethodBtn.addEventListener("click", function () {
                bridge.invoke("WinJS.xhr", { url: "http://www.msdn.microsoft.com/library", responseType: "text" }).done(function (result) {
                    _asyncMethodResult.innerText = result.responseText;
                }, function (e) {
                    _asyncMethodResult.innerText = e.description;
                });
            });

            _invokeSyncMethodBtn.addEventListener("click", function () {
                bridge.invoke("Math.pow", 2, 3).then(function (result) {
                    _syncMethodResult.innerText = result;
                }, function (e) {
                    _syncMethodResult.innerText = e.description;
                });
            });

            _invokeErrorMethodBtn.addEventListener("click", function () {
                bridge.invoke("Math.NotImplemented", "Error").then(function (result) {
                    _errorMethodResult.innerText = "";
                }, function (e) {
                    _errorMethodResult.innerText = e.description;
                });
            });

            _testSharableDataBtn.addEventListener("click", function () {
                bridge.invoke("CloudExperienceHost.Storage.SharableData.addValue", "Test", "Data").done(function () {
                    bridge.invoke("CloudExperienceHost.Storage.SharableData.getValue", "Test").then(function (result) {
                        _sharableDataMethodResult.innerText = result;
                    }, function (e) {
                        _sharableDataMethodResult.innerText = e.description;
                    });
                });
            });

            _testSessionStateBtn.addEventListener("click", function () {
                bridge.invoke("CloudExperienceHost.SessionState.addItem", "Test", "It is test").done(function () {
                    bridge.invoke("CloudExperienceHost.SessionState.getItem", "Test").then(function (result) {
                        _sessionStateResult.innerText = result;
                    }, function (e) {
                        _sessionStateResult.innerText = e.description;
                    });
                });
            });

            _testSessionStateForAppBtn.addEventListener("click", function () {
                var value = "Testing 1 2 3";
                bridge.invoke("CloudExperienceHost.SessionState.setState", value).done(function () {
                    bridge.invoke("CloudExperienceHost.SessionState.getState").then(function (result) {
                        if (result === value) {
                            _sessionStateForAppResult.innerText = "Test Passed: Value read: " +result + " Expected: " + value;
                        }
                        else {
                            _sessionStateForAppResult.innerText = "Test Failed:  Value read: " + result + " Expected: " + value;
                        }

                    }, function (e) {
                        _sessionStateForAppResult.innerText = e.description;
                    });
                });
            });

            _testNavigateBtn.addEventListener("click", function () {
                var eventArgs;
                if (_navigateAppendData.checked) {
                    eventArgs = new CloudExperienceHost.RedirectEventArgs(_navigateURL.value, _navigateKey.value, _navigateValue.value, "GET");
                } else {
                    eventArgs = _navigateURL.value;
                }

                bridge.fireEvent(CloudExperienceHost.Events.navigate, eventArgs);
            });

            _testCreateLocalAccountBtn.addEventListener("click", function () {
                bridge.invoke("CloudExperienceHost.LocalAccount.createLocalAccount", "testuser", "password", "passwordhint").done(function () {
                    _createLocalAccountResult.innerText = "Done";
                }, function (e) {
                    _createLocalAccountResult.innerText = e.description;
                });
            });

            _testBackBtn.addEventListener("click", function () {
                bridge.fireEvent(CloudExperienceHost.Events.goBack);
            });

            _testDoneSuccessBtn.addEventListener("click", function () {
                bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.success);
            });

            _testDoneCancelBtn.addEventListener("click", function () {
                bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.cancel);
            });

            _testCrashBtn.addEventListener("click", function () {
                bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.cancel);
                bridge.fireEvent(CloudExperienceHost.Events.navigate, _navigateURL.value);
            });

            _testShowEoAControlBtn.addEventListener("click", function () {
                bridge.fireEvent(CloudExperienceHost.Events.showEaseOfAccessControl);
            });

            _testSetOneDriveOptinBtn.onclick = function () {
                bridge.invoke("CloudExperienceHost.OneDrive.setOobeOneDriveOptin", 1).done(function () {
                    _setOneDriveOptinResult.innerText = "Done";
                }, function (e) {
                    _setOneDriveOptinResult.innerText = e.description;
                });
            };

            _testGetOneDriveOptinBtn.onclick = function () {
                bridge.invoke("CloudExperienceHost.OneDrive.getOobeOneDriveOptin").done(function (result) {
                    _getOneDriveOptinResult.innerText = result;
                }, function (e) {
                    _getOneDriveOptinResult.innerText = e.description;
                });
            };

            _testGetUserColorPreferenceBtn.onclick = function () {
                bridge.invoke("CloudExperienceHost.getUserPreferredColors").done(function (result) {
                    _userColorPreferenceResult.innerText = result;
                }, function (e) {
                    _userColorPreferenceResult.innerText = e.description;
                });
            };

            _testAuthenticateBtn.onclick = function () {
                bridge.invoke("CloudExperienceHost.getAuthToken").done(function (result) {
                    _authenticateResult.innerText = result;
                }, function (e) {
                    _authenticateResult.innerText = e.description;
                });
            };

            _testShouldShowInputSwitchBtn.onclick = function () {
                bridge.invoke("CloudExperienceHost.shouldShowInputSwitchButton").done(function (result) {
                    _shouldShowInputSwitchResult.innerText = result;
                }, function (e) {
                    _shouldShowInputSwitchResult.innerText = e.description;
                });
            };

            _testShowInputSwitchFlyoutBtn.onclick = function () {
                var rect = _testShowInputSwitchFlyoutBtn.getBoundingClientRect();
                bridge.invoke("CloudExperienceHost.showInputSwitchFlyout", rect.left, rect.top, rect.right, rect.bottom).done(function (result) {
                    _showInputSwitchFlyoutResult.innerText = "Done";
                }, function (e) {
                    _showInputSwitchFlyoutResult.innerText = e.description;
                });
            };

            _testGetIdentityProvidersBtn.onclick = function () {
                bridge.invoke("CloudExperienceHost.getAllowedIdentityProviders").done(function (result) {
                    _identityProvidersResult.innerText = JSON.stringify(result);
                }, function (e) {
                    _identityProvidersResult.innerText = e.description;
                });
            };

            _testLoadLocalAccountBtn.addEventListener("click", function () {
                bridge.fireEvent(CloudExperienceHost.Events.loadIdentityProvider, CloudExperienceHost.SignInIdentityProviders.Local);
            });

            _testTelemetryBtn.onclick = function () {
                bridge.invoke("CloudExperienceHost.Telemetry.getId").done(function (id) {
                    _testTelemetryResult.innerText = id;
                }, function (e) {
                    _testTelemetryResult.innerText = e.description;
                });
            };
            _testTelemetry1Btn.onclick = function () {
                bridge.invoke("CloudExperienceHost.Telemetry.logEvent", "Test").done(function (result) {
                    _testTelemetryResult.innerText = "Logged";
                }, function (e) {
                    _testTelemetryResult.innerText = e.description;
                });
            };

            _testTelemetry2Btn.onclick = function () {
                bridge.invoke("CloudExperienceHost.Telemetry.logEvent", "TestName", "TestValue").done(function (result) {
                    _testTelemetryResult.innerText = "Logged";
                }, function (e) {
                    _testTelemetryResult.innerText = e.description;
                });
            };

            _testTelemetry3Btn.onclick = function () {
                bridge.invoke("CloudExperienceHost.Telemetry.logEvent", "TestName", "TestValue", "Extra").done(function (result) {
                    _testTelemetryResult.innerText = "Logged";
                }, function (e) {
                    _testTelemetryResult.innerText = e.description;
                });
            };

            _testGetMSADeviceTicketBtn.onclick = function () {
                bridge.fireEvent(CloudExperienceHost.Events.postDeviceTicketToUrl, {targetUrl: _postTicketTarget.value, policy: _postTicketPolicy.value});
            };

            _testGetMSATicketBtn.onclick = function () {
                bridge.fireEvent(CloudExperienceHost.Events.postTicketToReturnUrl, { targetUrl: _postTicketTarget.value, policy: _postTicketPolicy.value});
            };

            _testGeographicRegionBtn.addEventListener("click", function () {
                bridge.invoke("CloudExperienceHost.Globalization.GeographicRegion.getAll").then(function (regions) {
                    _getGeographicRegionResult.innerText = JSON.stringify(regions);
                }, function (e) {
                    _getGeographicRegionResult.innerText = e.description;
                });
            });

            _testGetOEMRegistrationBtn.onclick = function () {
                var helper = new CloudExperienceHost.OEMRegistrationInfo.OEMRegistrationHelper(bridge);
                helper.initialize().then(function () {
                    helper.getPageDescriptor().then(function (result) {
                        _getOEMRegistrationResult.innerText = JSON.stringify(result);
                    }, function (e) {
                        _getOEMRegistrationResult.innerText = e.description;
                    });
                });
            }

            _testSaveOEMRegistration.onclick = function () {
                var helper = new CloudExperienceHost.OEMRegistrationInfo.OEMRegistrationHelper(bridge);
                helper.initialize().then(function () {
                    helper.saveOEMRegistrationInfo(JSON.parse(_oemRegistrationInfo.value)).then(function () {
                        _saveOEMRegistrationResult.innerText = "Success";
                    }, function (e) {
                        _saveOEMRegistrationResult.innerText = e.description;
                    });
                });
            }

            _getLinkContentBtn.onclick = function () {
                var helper = new CloudExperienceHost.OEMRegistrationInfo.OEMRegistrationHelper(bridge);
                helper.getLinkFileContent(_linkFilePath.value).then(function (fileContent) {
                    _getLinkContentResult.contentWindow.document.open('text/html', 'replace');
                    _getLinkContentResult.contentWindow.document.write(fileContent);
                    _getLinkContentResult.contentWindow.document.close();
                    _linkContentFlyout.show(_linkContentFlyout, _getLinkContentBtn, "top");
                }, function (e) {
                    _getLinkContentResult.innerText = e.description;
                });
            };

            WinJS.Promise.timeout(4000).then(function () {
                bridge.fireEvent(CloudExperienceHost.Events.visible, true);
            });

            bridge.invoke("CloudExperienceHost.getContext").done(function (context) {
                var result = getQueryStringValue("result", context.source);
                if ((result == CloudExperienceHost.AppResult.success) || (result == CloudExperienceHost.AppResult.fail)) {
                    bridge.fireEvent(CloudExperienceHost.Events.done, result);
                }
            });
        }
    });
})();
