(function(){
    function stringify(v){
        if(v===null||v===undefined)return 'null';
        if(typeof v==='string')return '"'+v.replace(/\\/g,'\\\\').replace(/"/g,'\\"').replace(/\r/g,'\\r').replace(/\n/g,'\\n')+'"';
        if(typeof v==='number'||typeof v==='boolean')return String(v);
        var a=[],k;if(v instanceof Array){for(k=0;k<v.length;k++)a.push(stringify(v[k]));return '['+a.join(',')+']';}
        for(k in v)if(v.hasOwnProperty(k))a.push(stringify(k)+':'+stringify(v[k]));return '{'+a.join(',')+'}';
    }
    app.beginSuppressDialogs();
    var out=new File('E:/github/persona-trial-and-error/Artifacts/FashionPlate/ae_inspection.json');
    try {
        var project=app.open(new File('E:/ae/item2/item2_3_cutout_stable.aep'));
        var report={bits:project.bitsPerChannel,workingSpace:project.workingSpace,items:[]};
        for(var i=1;i<=project.numItems;i++){
            var it=project.item(i),item={id:it.id,name:it.name,type:it.typeName};
            if(it.file)item.file=it.file.fsName;
            if(it.width){item.width=it.width;item.height=it.height;item.duration=it.duration;item.fps=it.frameRate;}
            if(it instanceof CompItem){
                item.workAreaStart=it.workAreaStart;item.workAreaDuration=it.workAreaDuration;item.layers=[];
                for(var j=1;j<=it.numLayers;j++){
                    var l=it.layer(j),r={name:l.name,enabled:l.enabled,inPoint:l.inPoint,outPoint:l.outPoint,startTime:l.startTime,stretch:l.stretch,source:l.source?l.source.name:null,sourceId:l.source?l.source.id:null};
                    try{r.position=l.transform.position.value;r.scale=l.transform.scale.value;r.anchor=l.transform.anchorPoint.value;r.matteType=l.trackMatteType;r.matteLayer=l.trackMatteLayer?l.trackMatteLayer.name:null;}catch(e){}
                    item.layers.push(r);
                }
            }
            report.items.push(item);
        }
        out.open('w');out.write(stringify(report));out.close();
        project.close(CloseOptions.DO_NOT_SAVE_CHANGES);
    }catch(e){out.open('w');out.write(stringify({error:e.toString(),line:e.line}));out.close();}
    app.endSuppressDialogs(false);app.quit();
})();
