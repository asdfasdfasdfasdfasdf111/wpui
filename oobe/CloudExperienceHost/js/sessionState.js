

"use strict";
var CloudExperienceHost;
(function (CloudExperienceHost) {
    (function (SessionState) {
        var Container = (function () {
            function Container() {
            }
            Container.getAppContainer = function () {
                var appContainer;
                var cxid = CloudExperienceHost.getCurrentNode().cxid;
                if (Container._container.hasOwnProperty(cxid)) {
                    appContainer = Container._container[cxid];
                } else {
                    appContainer = new Object;
                    Container._container[cxid] = appContainer;
                }
                return appContainer;
            };
            Container._container = new Object;
            return Container;
        })();

        function addItem(name, value) {
            Container.getAppContainer()[name] = value;
        }
        SessionState.addItem = addItem;

        function getItem(name) {
            return Container.getAppContainer()[name];
        }
        SessionState.getItem = getItem;
    })(CloudExperienceHost.SessionState || (CloudExperienceHost.SessionState = {}));
    var SessionState = CloudExperienceHost.SessionState;
})(CloudExperienceHost || (CloudExperienceHost = {}));
