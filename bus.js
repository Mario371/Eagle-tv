/* bus.js — tiny pub/sub event bus. Topics: lang:change, theme:change, lite:change, channel:play, channel:stop, channel:dead, panel:open, panel:close, clock:tick. */
(function (root) {
  "use strict";
  var map=Object.create(null);
  var Bus={
    on:function(topic,fn){if(typeof fn!=="function")return function(){};(map[topic]||(map[topic]=[])).push(fn);return function off(){Bus.off(topic,fn);};},
    off:function(topic,fn){var list=map[topic];if(!list)return;map[topic]=list.filter(function(f){return f!==fn;});if(!map[topic].length)delete map[topic];},
    emit:function(topic,payload){var list=map[topic];if(!list)return;for(var i=0;i<list.length;i++){try{list[i](payload);}catch(err){if(window.console&&console.error)console.error("[bus]",topic,err);}}},
    once:function(topic,fn){var off=Bus.on(topic,function(p){off();fn(p);});return off;},
    topics:function(){return Object.keys(map);}
  };
  root.Bus=Bus;
})(window);