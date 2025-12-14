#!/usr/bin/env node
import React from 'react';
import { render } from 'ink';
import meow from 'meow';
import { App } from './App.js';

const cli = meow(
  `
  Usage
    $ pm4

  Options
    --new, -n     Start a new game
    --continue    Continue saved game
    --debug       Enable debug mode

  Examples
    $ pm4 --new
    $ pm4 --continue
`,
  {
    importMeta: import.meta,
    flags: {
      new: {
        type: 'boolean',
        shortFlag: 'n',
      },
      continue: {
        type: 'boolean',
      },
      debug: {
        type: 'boolean',
      },
      name: {
        type: 'string',
      },
    },
  }
);

render(<App flags={cli.flags} />);
