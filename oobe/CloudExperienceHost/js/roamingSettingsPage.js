
(function () {
    "use strict";
    var roamingSettingsResources = {};
    var bridge = new CloudExperienceHost.Bridge();
    var dataModelControls = null;
    WinJS.UI.Pages.define("/views/roamingSettings.html", {
        init: function (element, options) {
            return new WinJS.Promise(function (completeDispatch, errorDispatch, progressDispatch) {
                bridge.invoke("CloudExperienceHost.RoamingSettings.localizedStrings").done(function (result) {
                    roamingSettingsResources = JSON.parse(result);
                    completeDispatch();
                }, errorDispatch, progressDispatch);
            });
        },
        ready: function (element, options) {
            
            bridge.invoke("CloudExperienceHost.RoamingSettings.initializeOptInPage").done(function (result) {
                if (result) {
                    try {
                        _populatePage();
                        bridge.fireEvent(CloudExperienceHost.Events.visible, true);
                    }
                    catch (ex) {
                        bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.fail);
                    }
                }
                else {
                    
                    bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.success);
                }
            });
            function _populatePage() {
                
                var setContentFor = [
                    Title,
                    LeadText,
                    nextButton
                ];
                var i = 0;
                for (i = 0; i < setContentFor.length; i++) {
                    setContentFor[i].textContent = roamingSettingsResources[setContentFor[i].id];
                }
                
                dataModelControls = [
                    SystemSettings_SyncSettings_SyncPersonalization_Toggle,
                    SystemSettings_SyncSettings_Windows_Toggle,
                    SystemSettings_SyncSettings_SyncBrowserSettings_Toggle,
                    SystemSettings_SyncSettings_SyncCredentials_Toggle,
                    SystemSettings_SyncSettings_SyncLanguage_Toggle,
                    SystemSettings_SyncSettings_SyncAccessibility_Toggle,
                    SystemSettings_SyncSettings_SyncMaster_Toggle
                ];
                _updateEnabledStates();
                for (i = 0; i < dataModelControls.length; i++) {
                    
                    bridge.invoke("CloudExperienceHost.RoamingSettings.getSettingDescription", dataModelControls[i].id).done(function (index) {
                        return function (result) {
                            dataModelControls[index].winControl.title = result;
                        };
                    }(i));
                    
                    bridge.invoke("CloudExperienceHost.RoamingSettings.getSettingProperty", dataModelControls[i].id, "DefaultValue").done(function (index) {
                        return function (result) {
                            dataModelControls[index].winControl.checked = result;
                        };
                    }(i));
                    
                    dataModelControls[i].addEventListener("change", _onViewChange.bind(this));
                }
                
                bridge.invoke("CloudExperienceHost.RoamingSettings.getSomeGroupPolicyBlockedMessage").done(function (message) {
                    GroupPolicyMessageArea.textContent = message;
                });
                nextButton.addEventListener("click", _onNext.bind(this));
            }
            function _onNext() {
                bridge.invoke("CloudExperienceHost.RoamingSettings.uninitialize").done(function () {
                    bridge.fireEvent(CloudExperienceHost.Events.done, CloudExperienceHost.AppResult.success);
                });
            }
            function _onViewChange(event) {
                bridge.invoke("CloudExperienceHost.RoamingSettings.setSettingValue", event.target.id, event.target.winControl.checked).done(function () {
                    _updateEnabledStates();
                });
            }
            function _updateEnabledStates() {
                for (var i = 0; i < dataModelControls.length; i++) {
                    
                    bridge.invoke("CloudExperienceHost.RoamingSettings.getSettingIsEnabled", dataModelControls[i].id).done(function (index) {
                        return function (isEnabled) {
                            dataModelControls[index].winControl.disabled = !isEnabled;
                        };
                    }(i));
                }
            }
        }
    });
})();
