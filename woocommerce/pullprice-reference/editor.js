(function (wp) {
  wp.blocks.registerBlockType('pullprice/reference', {
    edit: function () {
      return wp.element.createElement('div', wp.blockEditor.useBlockProps(),
        'PullPrice card reference · Set pullprice_card_url on each simple product. Preview its published page to check the printing.');
    },
    save: function () { return null; }
  });
})(window.wp);
