// Cube Composer, copyright 2015-2016 David Peter. MIT, see UPSTREAM-LICENSE.
// Excerpts from the publisher's PureScript 0.11.6 output, without UI or levels.
// See README.md for the source hash and scope of the bridge.
"use strict";
const {Data_Eq, Data_Functor, Data_List, Data_List_Types, Helper, ListHelper, Types} = require("./list.cjs");
const Transformer = {};

(function(exports) {
  var replaceMultiple = function (a) {
      return function (bs) {
          var replace = function (x) {
              var $2 = Data_Eq.eq(Types.eqCube)(x)(a);
              if ($2) {
                  return bs;
              };
              return Data_List.singleton(x);
          };
          return Data_Functor.map(Data_List_Types.functorList)(Data_List.concatMap(replace));
      };
  };
  var reject = function (f) {
      return Data_List.filter(function ($4) {
          return !f($4);
      });
  };
  var mapStack = function (c) {
      return Data_Functor.map(Data_List_Types.functorList)(function (v) {
          return Data_List.snoc(v)(c);
      });
  };
  var map2d = function ($5) {
      return Data_Functor.map(Data_List_Types.functorList)(Data_Functor.map(Data_List_Types.functorList)($5));
  };
  var replaceSingle = function (a) {
      return function (b) {
          var replace = function (x) {
              var $3 = Data_Eq.eq(Types.eqCube)(x)(a);
              if ($3) {
                  return b;
              };
              return x;
          };
          return map2d(replace);
      };
  };
  var clearEmpty = reject(Data_List["null"]);
  var mapReject = function (c) {
      return function ($6) {
          return clearEmpty(Data_Functor.map(Data_List_Types.functorList)(reject(function (v) {
              return Data_Eq.eq(Types.eqCube)(v)(c);
          }))($6));
      };
  };
  exports["clearEmpty"] = clearEmpty;
  exports["map2d"] = map2d;
  exports["mapReject"] = mapReject;
  exports["mapStack"] = mapStack;
  exports["reject"] = reject;
  exports["replaceMultiple"] = replaceMultiple;
  exports["replaceSingle"] = replaceSingle;
})(Transformer);


  var chapter0 = {
      name: "Introduction",
      transformers: Helper.fromArray([ Helper.tuple("replaceYbyR")({
          name: "map {Yellow}\u21a6{Red}",
          "function": Transformer.replaceSingle(Types.Yellow.value)(Types.Red.value)
      }), Helper.tuple("stackY")({
          name: "map (stack {Yellow})",
          "function": Data_Functor.map(Data_List_Types.functorList)(function (v) {
              return Data_List.snoc(v)(Types.Yellow.value);
          })
      }), Helper.tuple("replaceYbyYR")({
          name: "map {Yellow}\u21a6[{Red}{Yellow}]",
          "function": Transformer.replaceMultiple(Types.Yellow.value)(new Data_List_Types.Cons(Types.Yellow.value, new Data_List_Types.Cons(Types.Red.value, Data_List_Types.Nil.value)))
      }), Helper.tuple("rejectY")({
          name: "map (reject {Yellow})",
          "function": Transformer.mapReject(Types.Yellow.value)
      }) ]),
  };


  var chapter1 = {
      name: "Chapter 1",
      transformers: Helper.fromArray([ Helper.tuple("mapYtoYR")({
          name: "map {Yellow}\u21a6[{Red}{Yellow}]",
          "function": Transformer.replaceMultiple(Types.Yellow.value)(new Data_List_Types.Cons(Types.Yellow.value, new Data_List_Types.Cons(Types.Red.value, Data_List_Types.Nil.value)))
      }), Helper.tuple("mapCtoRC")({
          name: "map {Cyan}\u21a6[{Cyan}{Red}]",
          "function": Transformer.replaceMultiple(Types.Cyan.value)(new Data_List_Types.Cons(Types.Red.value, new Data_List_Types.Cons(Types.Cyan.value, Data_List_Types.Nil.value)))
      }), Helper.tuple("rejectY")({
          name: "map (reject {Yellow})",
          "function": Transformer.mapReject(Types.Yellow.value)
      }), Helper.tuple("rejectC")({
          name: "map (reject {Cyan})",
          "function": Transformer.mapReject(Types.Cyan.value)
      }), Helper.tuple("filterContainsR")({
          name: "filter (contains {Red})",
          "function": function ($1) {
              return Transformer.clearEmpty(Data_List.filter(ListHelper.contains(Types.eqCube)(Types.Red.value))($1));
          }
      }), Helper.tuple("stackR")({
          name: "map (stack {Red})",
          "function": Data_Functor.map(Data_List_Types.functorList)(function (v) {
              return Data_List.snoc(v)(Types.Red.value);
          })
      }), Helper.tuple("mapReverse")({
          name: "map reverse",
          "function": Data_Functor.map(Data_List_Types.functorList)(Data_List.reverse)
      }) ]),
  };


  var stackEqualColumns = function (v) {
      if (v instanceof Data_List_Types.Nil) {
          return Data_List_Types.Nil.value;
      };
      if (v instanceof Data_List_Types.Cons) {
          var split = Data_List.span(function (v1) {
              return Data_Eq.eq(Data_List_Types.eqList(Types.eqCube))(v1)(v.value0);
          })(v.value1);
          return new Data_List_Types.Cons(Data_List.concat(new Data_List_Types.Cons(v.value0, split.init)), stackEqualColumns(split.rest));
      };
      throw new Error("Failed pattern match at Levels.Chapter2 line 12, column 1 - line 12, column 33: " + [ v.constructor.name ]);
  };
  var chapter2 = {
      name: "Chapter 2",
      transformers: Helper.fromArray([ Helper.tuple("replaceYbyB")({
          name: "map {Yellow}\u21a6{Brown}",
          "function": Transformer.replaceSingle(Types.Yellow.value)(Types.Brown.value)
      }), Helper.tuple("replaceYbyBY")({
          name: "map {Yellow}\u21a6[{Yellow}{Brown}]",
          "function": Transformer.replaceMultiple(Types.Yellow.value)(new Data_List_Types.Cons(Types.Brown.value, new Data_List_Types.Cons(Types.Yellow.value, Data_List_Types.Nil.value)))
      }), Helper.tuple("replaceBbyOO")({
          name: "map {Brown}\u21a6[{Orange}{Orange}]",
          "function": Transformer.replaceMultiple(Types.Brown.value)(new Data_List_Types.Cons(Types.Orange.value, new Data_List_Types.Cons(Types.Orange.value, Data_List_Types.Nil.value)))
      }), Helper.tuple("rejectO")({
          name: "map (reject {Orange})",
          "function": Transformer.mapReject(Types.Orange.value)
      }), Helper.tuple("stackY")({
          name: "map (stack {Yellow})",
          "function": Transformer.mapStack(Types.Yellow.value)
      }), Helper.tuple("stackEqualColumns")({
          name: "stackEqualColumns",
          "function": stackEqualColumns
      }) ]),
  };


  var ooToC = function (v) {
      if (v instanceof Data_List_Types.Nil) {
          return Data_List_Types.Nil.value;
      };
      if (v instanceof Data_List_Types.Cons && (v.value0 instanceof Types.Orange && (v.value1 instanceof Data_List_Types.Cons && v.value1.value0 instanceof Types.Orange))) {
          return new Data_List_Types.Cons(Types.Cyan.value, ooToC(v.value1.value1));
      };
      if (v instanceof Data_List_Types.Cons) {
          return new Data_List_Types.Cons(v.value0, ooToC(v.value1));
      };
      throw new Error("Failed pattern match at Levels.Chapter3 line 16, column 1 - line 16, column 24: " + [ v.constructor.name ]);
  };
  var cxToX = function (v) {
      if (v instanceof Data_List_Types.Nil) {
          return Data_List_Types.Nil.value;
      };
      if (v instanceof Data_List_Types.Cons && (v.value0 instanceof Types.Cyan && v.value1 instanceof Data_List_Types.Cons)) {
          return new Data_List_Types.Cons(v.value1.value0, cxToX(v.value1.value1));
      };
      if (v instanceof Data_List_Types.Cons) {
          return new Data_List_Types.Cons(v.value0, cxToX(v.value1));
      };
      throw new Error("Failed pattern match at Levels.Chapter3 line 11, column 1 - line 11, column 24: " + [ v.constructor.name ]);
  };
  var chapter3 = {
      name: "Chapter 3",
      transformers: Helper.fromArray([ Helper.tuple("mapXtoOX")({
          name: "map {X}\u21a6[{X}{Orange}]",
          "function": Data_Functor.map(Data_List_Types.functorList)(Data_List.concatMap(function (x) {
              return new Data_List_Types.Cons(Types.Orange.value, new Data_List_Types.Cons(x, Data_List_Types.Nil.value));
          }))
      }), Helper.tuple("mapCXtoX")({
          name: "map [{X}{Cyan}]\u21a6{X}",
          "function": Data_Functor.map(Data_List_Types.functorList)(cxToX)
      }), Helper.tuple("mapOOtoC")({
          name: "map [{Orange}{Orange}]\u21a6{Cyan}",
          "function": Data_Functor.map(Data_List_Types.functorList)(ooToC)
      }), Helper.tuple("mapCtoO")({
          name: "map {Cyan}\u21a6{Orange}",
          "function": Transformer.replaceSingle(Types.Cyan.value)(Types.Orange.value)
      }) ]),
  };


  var partitionContains = function (cube) {
      return function (wall) {
          var parts = Data_List.partition(ListHelper.contains(Types.eqCube)(cube))(wall);
          return Data_List.concat(new Data_List_Types.Cons(parts.no, new Data_List_Types.Cons(parts.yes, Data_List_Types.Nil.value)));
      };
  };
  var chapter4 = {
      name: "Chapter 4",
      transformers: Helper.fromArray([ Helper.tuple("replaceYbyR")({
          name: "map {Yellow}\u21a6{Red}",
          "function": Transformer.replaceSingle(Types.Yellow.value)(Types.Red.value)
      }), Helper.tuple("replaceRbyC")({
          name: "map {Red}\u21a6{Cyan}",
          "function": Transformer.replaceSingle(Types.Red.value)(Types.Cyan.value)
      }), Helper.tuple("replaceCbyY")({
          name: "map {Cyan}\u21a6{Yellow}",
          "function": Transformer.replaceSingle(Types.Cyan.value)(Types.Yellow.value)
      }), Helper.tuple("partitionContainsC")({
          name: "partition (contains {Cyan})",
          "function": partitionContains(Types.Cyan.value)
      }), Helper.tuple("partitionContainsR")({
          name: "partition (contains {Red})",
          "function": partitionContains(Types.Red.value)
      }) ]),
  };

module.exports = Object.fromEntries([chapter0, chapter1, chapter2, chapter3, chapter4]
    .flatMap(chapter => chapter.transformers.map(([key, op]) => [key, op.function])));
