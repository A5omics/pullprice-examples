require 'liquid'
require 'json'
body,schema=File.read(File.join(__dir__, 'pullprice.liquid')).split('{% schema %}')
raise unless JSON.parse(schema.split('{% endschema %}').first)['enabled_on']['templates']==['product']
parser=Liquid::Template.parse(body,error_mode: :strict)
url='https://pull-price.com/cards/magic/fin-24219/cloud-midgar-mercenary-borderless-375'
cases={'valid'=>url,'unconfigured'=>nil,'missing'=>'https://pull-price.com/cards/magic/fin-24219/not-a-real-card-0000','variant'=>url,'trailing'=>url+'/','query'=>url+'?other=test','nested'=>url+'/embed','foreign'=>'https://example.org/cards/magic/set/slug','empty_part'=>'https://pull-price.com/cards/magic//sample','invalid'=>'https://pull-price.com/cards/magic/set/name here','dot'=>'https://pull-price.com/cards/./set/slug','percent'=>url+'%20','editor'=>nil,'nami'=>'https://pull-price.com/cards/onepiece/OP-05/nami-sp-op01-016'}
cases.merge!({'confirmed'=>url,'string_true'=>url,'editor_variant'=>url,'long'=>url+'a'*301,'fragment'=>url+'#price','bad_confirmed'=>url+'?q=1','blank'=>''})
cases.each do |k,v|
 html=parser.render!({'product'=>{'title'=>'Card "test" & <test>', 'has_only_default_variant'=>!%w[variant confirmed string_true editor_variant bad_confirmed].include?(k),'metafields'=>{'custom'=>{'pullprice_same_printing'=>{'value'=>k=='string_true' ? 'true' : %w[confirmed bad_confirmed].include?(k)},'pullprice_card'=>{'value'=>v}}}},'request'=>{'design_mode'=>k.start_with?('editor')}})
 show=%w[valid confirmed missing nami].include?(k)
 raise k unless html.include?('<iframe')==show && html.include?('href=')==show
 raise k if !show && !k.start_with?('editor') && !html.strip.empty?
 raise k if k.start_with?('editor') && !html.include?('custom.pullprice_')
 raise k if show && (!html.include?('&lt;test&gt;') || !html.include?(v+'/embed'))
 puts [k,html.include?('<iframe'),html.include?('href=')].join(' ')
end
