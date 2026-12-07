(function(){
    app.beginSuppressDialogs();
    var log=new File('E:/github/persona-trial-and-error/Artifacts/FashionPlate/ae_export_setup.txt');log.open('w');
    try{
        var p=app.open(new File('E:/ae/item2/item2_3_cutout_stable.aep'));
        var c=null;for(var i=1;i<=p.numItems;i++)if(p.item(i).name==='C0742'&&p.item(i) instanceof CompItem)c=p.item(i);
        if(!c)throw new Error('No C0742 composition');
        while(p.renderQueue.numItems)p.renderQueue.item(1).remove();
        var q=p.renderQueue.items.add(c);q.timeSpanStart=0;q.timeSpanDuration=c.workAreaDuration;
        q.setSettings({'Quality':'Best','Resolution':'Full'});
        var om=q.outputModule(1);log.writeln('Templates: '+om.templates.join(' | '));
        om.applyTemplate('TIFF Sequence with Alpha');
        // Built-in TIFF alpha template defines channel/depth properties, which AE exposes read-only.
        var folder=new Folder('E:/github/persona-trial-and-error/blender/Footage/ITEM2/rgba');folder.create();
        om.file=new File(folder.fsName+'/item2_[#####].tif');
        p.save(new File('E:/github/persona-trial-and-error/Artifacts/FashionPlate/item2_export_queue.aep'));
        log.writeln('READY '+c.width+'x'+c.height+' frames='+Math.round(c.workAreaDuration*c.frameRate));
        log.writeln(om.getSettings(GetSettingsFormat.STRING).toSource());
        p.close(CloseOptions.DO_NOT_SAVE_CHANGES);
    }catch(e){log.writeln('ERROR '+e.toString()+' line '+e.line);}
    log.close();app.endSuppressDialogs(false);app.quit();
})();
