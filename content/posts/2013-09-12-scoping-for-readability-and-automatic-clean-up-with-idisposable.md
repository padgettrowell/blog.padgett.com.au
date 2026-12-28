---
title: Scoping for readability and automatic clean-up with IDisposable()
date: 2013-09-12T11:55:00+08:00
slug: scoping-for-readability-and-automatic-clean-up-with-idisposable
params:
  source: WordPress
  original: https://padgettrowell.wordpress.com/2013/09/12/scoping-for-readability-and-automatic-clean-up-with-idisposable/
  archived: https://web.archive.org/web/20140403012446/https://padgettrowell.wordpress.com/2013/09/12/scoping-for-readability-and-automatic-clean-up-with-idisposable/
---

This is a simple trick that I find makes my code more readable, and reduces the amount of code I need to write to explicitly scope \***something**\*. It avoids the need to have to manually clean up, or reset some state. In the sample below I’ve used this to highlight the output on a console app to a user defined font colour. It’s really simple, DRY, and a great example:

Rather than writing this:

```csharp
Console.WriteLine("Starting...");

Console.ForegroundColor = ConsoleColor.Yellow;

while(!_server.IsComplete)
{
    Console.WriteLine(_server.Progress);
    System.Threading.Thread.Sleep(1000);
}

Console.ResetColor();
```

I can now do this:

```csharp
Console.WriteLine("Starting...");
using (new ScopedConsoleColour(ConsoleColor.Yellow))
{
    while (!_server.IsComplete)
    {
        Console.WriteLine(_server.Progress);
        System.Threading.Thread.Sleep(1000);
    }
}
```

Based on a defined class of:

```csharp
class ScopedConsoleColour : IDisposable
{
    public ScopedConsoleColour(System.ConsoleColor colour)
    {
        Console.ForegroundColor = colour;
    }

    public void Dispose()
    {
        Console.ResetColor();
    }
}
```

Implementing IDisposable ensures your state gets reset based on your scope. Another common use for this approach is for setting a wait cursor in a Windows form application. I’m sure there are many others great uses!

While this example is trivial, and only really saves 2 lines of code – I find it helps maintain readability as my project size increases, and reduced bugs if I forget to reset state because of an unexpected execution path – like when an exception gets thrown.
