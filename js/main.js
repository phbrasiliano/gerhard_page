var NAV_LABELS = {
  de: { home: "Gerhard Stalze", bio: "Über mich", works: "Werk",  contact: "Kontakt", lang: "EN" },
  en: { home: "Gerhard Stalze", bio: "About",     works: "Works", contact: "Contact", lang: "DE" }
};

function navLangSwitch(lang) {
  var labels = NAV_LABELS[lang];
  $("#homeNav").text(labels.home);
  $("#bioNav").text(labels.bio);
  $("#worksNav").text(labels.works);
  $("#contactNav").text(labels.contact);
  $("#lanButton").text(labels.lang).attr("lang", labels.lang.toLowerCase());
  // Keep the document language in step, for screen readers and search engines.
  document.documentElement.lang = lang;
}

$(document).ready(function () {
  var language = "de";
  var content = "home";

  tableGenerator(songJson);
  filterGenerator(instrumentList);
  navLangSwitch(language);

  // Fade out whatever is visible and show the current section in the current language.
  function showContent() {
    $(".content").fadeOut().promise().done(function () {
      $("." + content + "." + language).fadeIn();
    });
  }

  function showSection(navLink, section) {
    content = section;
    $(".navbar a").removeClass("active");
    $(navLink).addClass("active");
    showContent();
  }

  $("#homeNav").click(function (e) { e.preventDefault(); showSection(this, "home"); });
  $("#bioNav").click(function (e) { e.preventDefault(); showSection(this, "bio"); });
  $("#worksNav").click(function (e) { e.preventDefault(); showSection(this, "works"); });
  $("#contactNav").click(function (e) { e.preventDefault(); showSection(this, "contact"); });

  $("#lanButton").click(function (e) {
    e.preventDefault();
    language = (language === "de") ? "en" : "de";
    navLangSwitch(language);
    showContent();
  });

  // Instrument filter. Both language tables and both dropdowns are kept in sync,
  // so switching language keeps the same filter applied and highlighted.
  // Pass null to show every work.
  function applyFilter(instrument) {
    var items = $("#dropDownDe .dropdown-item, #dropDownEn .dropdown-item");
    items.removeClass("active");
    if (instrument === null) {
      items.filter(".reset").addClass("active");
    } else {
      items.filter(function () { return $(this).text() === instrument; }).addClass("active");
    }

    $(".table").fadeOut().promise().done(function () {
      $("#tbodyDe tr, #tbodyEn tr").each(function () {
        var instruments = $(this).find(".instrumentList").text().split(",");
        var visible = instrument === null || instruments.includes(instrument);
        $(this).css("display", visible ? "" : "none");
      });
      this.fadeIn();
    });
  }

  $(".dropdown-item").click(function (e) {
    e.preventDefault();
    // Clicking "All", or clicking the active instrument again, clears the filter.
    if ($(this).hasClass("reset") || $(this).hasClass("active")) {
      applyFilter(null);
    } else {
      applyFilter($(this).text());
    }
  });
});
