---
title: Returning a DTO from a one to many relationship
date: 2011-02-27T03:36:24+00:00
slug: returning-a-dto-from-a-one-to-many-relationship
params:
  source: WordPress
  original: https://padgettrowell.wordpress.com/2011/02/27/returning-a-dto-from-a-one-to-many-relationship/
  archived: https://web.archive.org/web/20190719231030/https://padgettrowell.wordpress.com/2011/02/27/returning-a-dto-from-a-one-to-many-relationship/
---

Wrote this neat query the other day. It queries a 1:M relationship (a make can have zero or more models) and returns a list of tuples, with the third property being a dictionary of makes. This neatly preserves the make/model relationship and returns the entire hierarchy in one database call. Thanks to [Blair Davidson](http://bjdavidson.wordpress.com/) for the help on this!

```csharp
public IEnumerable<System.Tuple<string,int,Dictionary<string, int>>> SelectAllMakeModelsAsReverseDictionary()
{
    var session = GetCurrentSession();

    return session.Query<Model>()
        .Where(x => !x.IsDeleted)
        .Select(x => new
                         {
                             MakeId = x.Make.Id,
                             MakeName = x.Make.Name,
                             ModelId = x.Id,
                             ModelName = x.Name
                         })
        .AsEnumerable()
        .GroupBy(x => new {x.MakeId, x.MakeName})
        .Select(x => Tuple.Create(x.Key.MakeName,x.Key.MakeId,x.Select(y => y).ToDictionary(z => z.ModelName, z => z.ModelId, StringComparer.OrdinalIgnoreCase)));
}
```
